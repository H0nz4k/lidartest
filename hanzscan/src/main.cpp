#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Wire.h>
#include "config.h"
#include "scan_core.h"
#include "web_page.h"

using namespace hanzscan;
HardwareSerial lidar(1);
WebServer server(80);
Decoder decoder;
Revolution rev;
enum class State { Idle, Move, Settle, Capture, Ready, Done, Fault };
State state = State::Idle;
const char* reason = "Manual zero required";
bool zeroed = false;
uint32_t runId = 0, lastFrame = 0, phaseTime = 0, lastStep = 0;
unsigned slice = 0;
long position = 0, target = 0;
constexpr unsigned LAST_SLICE = (SCAN_ARC_DEG+SCAN_INCREMENT_DEG-1)/SCAN_INCREMENT_DEG;
uint16_t speed = 0;
bool mpuOk = false;
int16_t ax=0, ay=0, az=0;
uint32_t lastMpu = 0;

const char* stateName() {
    switch (state) {
        case State::Idle: return "idle"; case State::Move: return "move";
        case State::Settle: return "settle"; case State::Capture: return "capture";
        case State::Ready: return "ready"; case State::Done: return "done";
        default: return "fault";
    }
}
bool active() { return state==State::Move || state==State::Settle || state==State::Capture || state==State::Ready; }
bool safeLimits() { return digitalRead(PIN_LIMIT_LOW)==LOW && digitalRead(PIN_LIMIT_HIGH)==LOW; }
bool sensorLive() { return decoder.good && millis()-lastFrame < 700; }
void disableMotor() { digitalWrite(PIN_STEP, LOW); digitalWrite(PIN_ENABLE, HIGH); }
void fault(const char* msg) {
    disableMotor(); state = State::Fault; zeroed = false; reason = msg;
}
void beginSlice() {
    target = targetSteps(slice, SCAN_INCREMENT_DEG, SCAN_ARC_DEG, SCAN_STEPS_PER_REV);
    state = State::Move; reason = "Scanning"; phaseTime = millis();
    lastStep = micros();
}
void status() {
    String s; s.reserve(600);
    s += "{\"state\":\""; s += stateName(); s += "\",\"reason\":\""; s += reason;
    s += "\",\"motion\":"; s += SCAN_MOTION_ENABLED ? "true":"false";
    s += ",\"zeroed\":"; s += zeroed ? "true":"false";
    s += ",\"sensor\":"; s += sensorLive() ? "true":"false";
    s += ",\"limits\":"; s += safeLimits() ? "true":"false";
    s += ",\"frames\":"; s += decoder.good;
    s += ",\"crcErrors\":"; s += decoder.bad;
    s += ",\"rpm\":"; s += String(speed/6.0f,1);
    s += ",\"run\":"; s += runId;
    s += ",\"slice\":"; s += slice;
    s += ",\"total\":"; s += LAST_SLICE+1;
    s += ",\"angle\":"; s += String(360.0*position/SCAN_STEPS_PER_REV,3);
    s += ",\"mpu\":"; s += mpuOk ? "true":"false";
    s += ",\"accel\":["; s += ax; s += ','; s += ay; s += ','; s += az; s += "]";
    s += ",\"thetaSign\":"; s += SCAN_THETA_SIGN;
    s += ",\"thetaZero\":"; s += String(SCAN_THETA_ZERO_DEG,3);
    s += ",\"pivot\":["; s += String(SCAN_PIVOT_RADIAL_M,4); s += ',';
    s += String(SCAN_PIVOT_TANGENTIAL_M,4); s += ','; s += String(SCAN_PIVOT_VERTICAL_M,4); s += "]}";
    server.sendHeader("Cache-Control","no-store");
    server.send(200,"application/json",s);
}
bool apiPost() {
    if (server.header("X-HanzScan") != "1") {
        server.send(403,"text/plain","Local UI header required"); return false;
    }
    return true;
}
void reject(const char* msg) { server.send(409,"text/plain",msg); }
void sendSlice() {
    if (state!=State::Ready) { reject("No slice ready"); return; }
    String s; if(!s.reserve(24000)) { fault("Out of memory"); server.send(503,"text/plain","Out of memory"); return; }
    s += "{\"run\":"; s += runId; s += ",\"slice\":"; s += slice;
    s += ",\"angle\":"; s += String(360.0*position/SCAN_STEPS_PER_REV,6);
    s += ",\"points\":[";
    for(size_t i=0;i<rev.count;++i) {
        if(i) s += ',';
        auto p=rev.points[i]; s += '['; s += p.angle; s += ','; s += p.mm; s += ','; s += p.intensity; s += ']';
    }
    s += "]}";
    server.sendHeader("Cache-Control","no-store");
    server.send(200,"application/json",s);
}
void setupHttp() {
    const char* headers[]={"X-HanzScan"};
    server.collectHeaders(headers,1);
    server.on("/",HTTP_GET,[]{server.send_P(200,"text/html; charset=utf-8",WEB_PAGE);});
    server.on("/api/status",HTTP_GET,status);
    server.on("/api/slice",HTTP_GET,sendSlice);
    server.on("/api/zero",HTTP_POST,[]{
        if(!apiPost()) return;
        if(active() || !safeLimits()) {reject("Stop first; check both NC switches");return;}
        disableMotor(); position=target=0; slice=0; state=State::Idle;
        zeroed=true; reason="Manual zero accepted; verify real position"; status();
    });
    server.on("/api/start",HTTP_POST,[]{
        if(!apiPost()) return;
        if(!SCAN_MOTION_ENABLED || !zeroed || active() || !safeLimits() || !sensorLive()) {
            reject("Motion locked, zero missing, limit open or LiDAR offline"); return;
        }
        ++runId; slice=0; zeroed=false;
        digitalWrite(PIN_DIR,SCAN_DIR_HIGH?HIGH:LOW);
        digitalWrite(PIN_ENABLE,LOW); beginSlice(); status();
    });
    server.on("/api/ack",HTTP_POST,[]{
        if(!apiPost()) return;
        if(!server.hasArg("run") || !server.hasArg("slice") || state!=State::Ready ||
           server.arg("run") != String(runId) || server.arg("slice") != String(slice)) {
            reject("Stale acknowledgement"); return;
        }
        if(!safeLimits() || !sensorLive()) {fault("Limit or sensor stopped");status();return;}
        if(slice==LAST_SLICE) {
            disableMotor(); state=State::Done; reason="Complete - manual reset to zero required";
        } else {++slice;beginSlice();}
        status();
    });
    server.on("/api/stop",HTTP_POST,[]{
        if(!apiPost()) return;
        fault("Stopped by operator"); status();
    });
    server.begin();
}
void sampleMpu() {
    if(!SCAN_MPU_ENABLED || active() || millis()-lastMpu<500) return;
    lastMpu=millis();
    Wire.beginTransmission(0x68); Wire.write(0x3b);
    if(Wire.endTransmission(false)!=0 || Wire.requestFrom(0x68,6)!=6) {mpuOk=false;return;}
    auto readAxis=[](){uint8_t hi=Wire.read();uint8_t lo=Wire.read();return int16_t((uint16_t(hi)<<8)|lo);};
    ax=readAxis();ay=readAxis();az=readAxis();mpuOk=true;
}
void setup() {
    // External EN pull-up is mandatory during reset/flash.
    digitalWrite(PIN_ENABLE,HIGH); pinMode(PIN_ENABLE,OUTPUT); disableMotor();
    pinMode(PIN_STEP,OUTPUT); pinMode(PIN_DIR,OUTPUT);
    pinMode(PIN_LIMIT_LOW,INPUT_PULLUP);pinMode(PIN_LIMIT_HIGH,INPUT_PULLUP);
    Serial.begin(115200);
    lidar.setRxBufferSize(4096);
    lidar.begin(LIDAR_BAUD,SERIAL_8N1,PIN_RX,-1); // receive-only: physically leave TX unconnected
    if(SCAN_MPU_ENABLED) {
        Wire.begin(PIN_SDA,PIN_SCL,100000);
        Wire.beginTransmission(0x68); Wire.write(0x6b);Wire.write(0);Wire.endTransmission();
    }
    WiFi.mode(WIFI_AP);
    if(!WiFi.softAP("HanzScan-3D",SCAN_AP_PASSWORD,1,0,1)) {fault("WiFi failed");return;}
    setupHttp();
    Serial.println(WiFi.softAPIP());
}
void loop() {
    // No steps occur during HTTP handling, UART decoding or capture.
    if(active() && !safeLimits()) fault("NC travel switch opened");
    Frame f{};
    for(int n=0;n<512 && lidar.available();++n) {
        if(decoder.feed(uint8_t(lidar.read()),f)) {
            lastFrame=millis();speed=f.speed;
            if(state==State::Capture) {
                for(const auto& p:f.points) rev.feed(p);
                if(rev.overflow) fault("Slice capacity exceeded");
                else if(rev.done) {
                    if(!rev.count) fault("No valid distances");
                    else {state=State::Ready;phaseTime=millis();}
                }
            }
        }
    }
    if(active() && !sensorLive()) fault("LiDAR data timeout");
    switch(state) {
        case State::Move:
            if(position>=target) {state=State::Settle;phaseTime=millis();}
            else if(micros()-lastStep>=STEP_INTERVAL_US && safeLimits()) {
                digitalWrite(PIN_STEP,HIGH);delayMicroseconds(4);digitalWrite(PIN_STEP,LOW);
                ++position;lastStep=micros();
            }
            break;
        case State::Settle:
            if(millis()-phaseTime>=SETTLE_MS) {rev.reset();state=State::Capture;phaseTime=millis();}
            break;
        case State::Capture:
            if(millis()-phaseTime>=CAPTURE_TIMEOUT_MS) fault("No complete revolution");
            break;
        case State::Ready:
            if(millis()-phaseTime>=CLIENT_TIMEOUT_MS) fault("Browser acknowledgement timeout");
            break;
        default: break;
    }
    sampleMpu();
    server.handleClient();
}
