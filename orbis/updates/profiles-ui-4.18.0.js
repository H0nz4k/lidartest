 const profile=q('#stProfile'),details=q('#stDetails');
 function describeProfile(r){
  details.replaceChildren();
  if(!r.info)return;
  details.textContent=r.info;
  if(!r.rows?.length||r.axis===undefined)return;
  const more=d.createElement('details'),head=d.createElement('summary');
  head.textContent='Řezy · osa '+'XYZ'[r.axis];more.append(head);
  for(const row of r.rows){
   const el=d.createElement('div');
   el.textContent=(row.i+1)+'. '+row.z.toFixed(2)+' m · Ø '+Math.round(200*row.r)+' cm · oblouk '+row.arc+'°';
   more.append(el);
  }
  details.append(more);
 }
 q('#stShape').onclick=()=>splitProfile(profile.value);
