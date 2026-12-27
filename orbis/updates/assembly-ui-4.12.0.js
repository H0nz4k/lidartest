const sets=el('sets'),extra=el('extra'),manualId=300;
function includesPart(id,label){
 return id<256?id===label:parts.sets[id].ids.includes(label)
}
function registerSet(id,label,ids){
 const count=ids.reduce((sum,i)=>sum+parts.counts[i],0);
 parts.sets[id]={ids,label};parts.counts[id]=count;parts.names[id]=label+' · '+ids.map(i=>'#'+i).join(' + ');
 for(const list of [sets,partsList]){
  Array.from(list.options).find(o=>+o.value===id)?.remove();
  list.add(new Option(label+' · '+ids.length+(ids.length<5?' díly · ':' dílů · ')+fmt(count),id))
 }
}
function initSets(){
 parts.sets={};
 const proposed=proposeAssemblies(current,parts);
 sets.replaceChildren(new Option('Vše · návrhy '+proposed.length,-1));
 extra.replaceChildren(new Option('Vyber další díl',-1));
 for(const i of parts.order)if(i)extra.add(new Option('#'+i+' · '+parts.names[i]+' · '+fmt(parts.counts[i]),i));
 proposed.forEach((v,i)=>registerSet(256+i,v.label,v.members.map(t=>t.id)))
}
function selectSet(id){partsList.value=id;partsList.onchange()}
sets.onchange=()=>selectSet(+sets.value);
function editSet(ids){
 if(aiStatus.textContent.startsWith('Sestava · '))aiStatus.textContent='';
 if(ids.length===1){selectSet(ids[0]);return}
 registerSet(manualId,'Vlastní sestava',ids);
 selectSet(manualId)
}
function syncSet(){
 if(aiStatus.textContent.startsWith('Sestava · ')&&parts.lastSet!==chosenPart())aiStatus.textContent='';
 parts.lastSet=chosenPart();
 const id=chosenPart(),active=parts.sets[id],ids=active?active.ids:id>0?[id]:[];
 sets.value=active?id:-1;
 const box=el('members');box.replaceChildren();
 el('addPiece').disabled=extra.disabled=!ids.length||ids.length>=8;
 extra.value=-1;
 if(!active)return;
 for(const i of ids){
  const button=document.createElement('button');
  button.textContent='#'+i+' ×';button.title='Odebrat '+parts.names[i]+' z náhledu';
  button.onclick=()=>editSet(ids.filter(n=>n!==i));box.append(button)
 }
}
el('addPiece').onclick=()=>{
 const id=chosenPart(),j=+extra.value,ids=parts.sets[id]?.ids||[id];
 if(j<1||id<1||ids.length>=8||ids.includes(j)){tip('Vyber jiný díl.');return}
 editSet([...ids,j])
};
