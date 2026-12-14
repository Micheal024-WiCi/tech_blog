// SPDX-License-Identifier: Apache-2.0
// Keep the page usable even if a browser disables clipboard or local storage.
const searchBox=q('#search'), keyword=q('#keyword'), results=q('#found');
function search(){
 const term=keyword.value.trim().toLowerCase();
 results.replaceChildren();
 const hits=[];
 for(const article of all('main article')){
   const title=article.querySelector('h1').textContent;
   const matchTitle=title.toLowerCase().includes(term);
   let best=null;
   for(const el of article.querySelectorAll('h2,h3,p,pre,li,tr,summary')){
     if(el.closest('[data-platform][hidden]'))continue;
     const text=el.textContent.replace(/\s+/g,' ').trim();
     const at=text.toLowerCase().indexOf(term);
     if(at<0)continue;
     const score=el.matches('h2,h3')?2:1;
     if(!best||best.score<score)best={el,text,at,score};
   }
   if(!matchTitle&&!best)continue;
   const a=document.createElement('a');
   a.href='#'+article.id;
   a.textContent=title;
   if(best){
     const {el,text,at}=best;
     const detail=document.createElement('small');
     const start=Math.max(0,at-28);
     detail.textContent=(start?'…':'')+text.slice(start,at);
     const mark=document.createElement('mark');
     mark.textContent=text.slice(at,at+term.length);
     detail.append(mark,text.slice(at+term.length,at+term.length+55)+(text.length>at+term.length+55?'…':''));
     a.append(detail);
     if(!matchTitle&&el.id)a.href='#'+el.id;
   }
   a.addEventListener('click',e=>{
     e.preventDefault();
     searchBox.close();
     if(location.hash!==a.hash)history.pushState(null,'',a.hash);
     show();
     if(best&&!matchTitle){
       const parent=best.el.closest('details');
       if(parent)parent.open=true;
       best.el.scrollIntoView({block:'center'});
     }
   });
   hits.push({a,score:matchTitle?3:best.score});
 }
 if(!hits.length){
   const p=document.createElement('p');
   p.textContent='没有匹配结果。试试其他关键词，或切换到全部平台。';
   results.append(p);
 }
 hits.sort((a,b)=>b.score-a.score).forEach(hit=>results.append(hit.a));
 results.scrollTop=0;
}
q('#find').onclick=()=>{keyword.value='';searchBox.showModal();search();keyword.focus()};
keyword.oninput=search;
keyword.onkeydown=e=>{
 if(e.isComposing)return;
 if(e.key==='Enter'||e.key==='ArrowDown'){
   e.preventDefault();
   const first=results.querySelector('a');
   if(first)e.key==='Enter'?first.click():first.focus();
 }
};
document.addEventListener('keydown',e=>{
 if(e.key==='/'&&!searchBox.open&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.target.closest('input,textarea,select,[contenteditable]')){
   e.preventDefault();q('#find').click();
 }
});
searchBox.onclick=e=>{if(e.target===searchBox)searchBox.close()};
all('.share').forEach(button=>button.onclick=async()=>{
 const target=button.closest('article').id;
 const url=location.protocol==='file:'?'https://micheal024-wici.github.io/tech_blog/#'+target:location.href.split('#')[0].split('?')[0]+'#'+target;
 try{
   await navigator.clipboard.writeText(url);button.textContent='已复制';
   setTimeout(()=>button.textContent='复制本页链接',1600);
 }catch{prompt('复制此页链接',url)}
});
const reading=document.createElement('div');
reading.id='reading';
q('#home .hero').after(reading);
function progress(){
 const checked=all('.task input:checked').length,total=all('.task input').length;
 const bar=document.createElement('progress');
 bar.max=total;bar.value=checked;
 bar.setAttribute('aria-label','贡献练习进度');
 const next=all('.task input:not(:checked)')[0]?.closest('article');
 const resume=document.createElement('a');
 resume.href=next?'#'+next.id:'#contribute';
 resume.textContent=next?'继续第 '+next.id.slice(1)+' 章 →':'查看贡献指南 →';
 reading.replaceChildren('贡献练习　'+checked+' / '+total,bar,resume);
}
all('.task input').forEach(el=>el.addEventListener('change',progress));
progress();
