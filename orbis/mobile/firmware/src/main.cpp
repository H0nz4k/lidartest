// Orbis Scan C3 0.3.1: USB hold-to-jog, telemetry protocol 0.1.0.
#include "jog.h"
#include <Arduino.h>
#include <driver/uart.h>
#include <scan_core.h>

constexpr int EN_PIN=5, DIR_PIN=D1, STEP_PIN=D2, RX_PIN=20;
static_assert(DIR_PIN==3 && STEP_PIN==4 && EN_PIN==5, "Check XIAO C3 A4988 wiring");
UsbHold hold;
Jog jog;
constexpr auto port=UART_NUM_1;
hanzscan::Decoder lidar(hanzscan::LidarModel::S9);
uint32_t received=0, dropped=0, lastReport=0;
bool uartReady=false;

void setup(){
    // External EN pull-up is required during reset, before setup runs.
    gpio_set_level(static_cast<gpio_num_t>(EN_PIN),1);
    pinMode(EN_PIN,OUTPUT);
    digitalWrite(EN_PIN,HIGH);
    pinMode(STEP_PIN,OUTPUT);
    digitalWrite(STEP_PIN,LOW);
    pinMode(DIR_PIN,OUTPUT);
    digitalWrite(DIR_PIN,LOW);
    // At 26 kB/s, buffer about 0.6 s of host scheduling jitter.
    if(!Serial.setTxBufferSize(16384)) Serial.setTxBufferSize(4096);
    Serial.begin(115200);
    Serial.setTxTimeoutMs(0);
    uart_config_t cfg{};
    cfg.baud_rate=115200;
    cfg.data_bits=UART_DATA_8_BITS;
    cfg.parity=UART_PARITY_DISABLE;
    cfg.stop_bits=UART_STOP_BITS_1;
    cfg.flow_ctrl=UART_HW_FLOWCTRL_DISABLE;
    cfg.source_clk=UART_SCLK_APB;
    uartReady=uart_param_config(port,&cfg)==ESP_OK &&
        uart_set_pin(port,UART_PIN_NO_CHANGE,RX_PIN,UART_PIN_NO_CHANGE,UART_PIN_NO_CHANGE)==ESP_OK &&
        uart_driver_install(port,4096,0,0,nullptr,0)==ESP_OK;
}

void emitLine(const char *line,size_t length,int reserve=0){
    if(Serial.availableForWrite()<int(length)+reserve ||
       Serial.write(reinterpret_cast<const uint8_t*>(line),length)!=length) ++dropped;
}

void loop(){
    uint32_t sample=millis();
    bool fresh=false;
    if(hold.active(sample) || (jog.phase!=Jog::Holding && jog.phase!=Jog::Moving)){
        for(int i=0;i<32 && Serial.available();++i){
            fresh=hold.feed(sample,Serial.read()) || fresh;
            if(!hold.held && !hold.pos) break;
        }
    }
    auto action=jog.tick(sample,hold.active(sample),fresh);
    if(action==Jog::Enable) digitalWrite(EN_PIN,LOW);
    if(action==Jog::Pulse){
        digitalWrite(STEP_PIN,HIGH);
        delayMicroseconds(5);
        digitalWrite(STEP_PIN,LOW);
    }
    if(action==Jog::Disable) digitalWrite(EN_PIN,HIGH);
    uint8_t data[128];
    int n=uartReady?uart_read_bytes(port,data,sizeof(data),0):0;
    char line[160];
    for(int i=0;i<n;++i){
        ++received;
        hanzscan::Frame f;
        if(!lidar.feed(data[i],f))continue;
        // Last byte decoded on C3, not the optical sample timestamp.
        int len=snprintf(line,sizeof(line),"S9,%lu,%lu,%u",(unsigned long)lidar.good,(unsigned long)micros(),f.speed);
        for(unsigned j=0;j<f.count;j++){
            const auto &p=f.points[j];
            len+=snprintf(line+len,sizeof(line)-len,",%u:%u",p.angle,p.mm);
        }
        line[len++]='\n';
        // Keep room for FW / ORBIS even if the host pauses during a jog.
        emitLine(line,len,384);
    }
    uint32_t now=millis();
    if(now-lastReport>=1000 || action==Jog::Enable || action==Jog::Disable){
        lastReport=now;
        int info=snprintf(line,sizeof(line),"FW,0.3.1,STEP,%u,EN_LOW,%u\n",jog.count,unsigned(jog.phase==Jog::Moving));
        emitLine(line,info);
        int len=snprintf(line,sizeof(line),"ORBIS,0.1.0,%u,%lu,%lu,%lu,%lu\n",unsigned(uartReady),
            (unsigned long)received,(unsigned long)lidar.good,(unsigned long)lidar.bad,(unsigned long)dropped);
        emitLine(line,len);
    }
    if(n<=0)delay(1);
}
