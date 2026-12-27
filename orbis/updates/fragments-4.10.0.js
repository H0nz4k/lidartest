// Reclaim only tiny discarded components with independent, close contacts.
// Do not propagate through recovered voxels or join two retained objects.
function recoverFragments(fragments,lookup,step,Y,Z,firstObject){
 const edges=[];
 for(const a of [-1,1])for(const b of [-1,1])edges.push(a+b*Y,a+b*Z,a*Y+b*Z);
 const pending=[];
 let recovered=0;
 for(const group of fragments){
  if(group.length<2||group.length>7)continue;
  const anchors=new Set();
  let target=0,touched=0,ambiguous=false;
  for(const v of group){
   let near=false;
   for(const d of edges){
    const t=lookup(v.key+d);
    if(!t||t.id<=0||t.n<2||(t.x-v.x)**2+(t.y-v.y)**2+(t.z-v.z)**2>(1.55*step)**2)continue;
    if(t.id<firstObject||target&&target!==t.id){ambiguous=true;break}
    target=t.id;anchors.add(t);near=true
   }
   if(ambiguous)break;
   if(near)touched++
  }
  if(!ambiguous&&anchors.size>=2&&touched>=Math.max(2,group.length*.5))pending.push([group,target])
 }
 for(const [group,id] of pending)for(const v of group){v.id=id;recovered+=v.n}
 return recovered
}
