'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const source=['comparisonState','render'].map(name=>html.split('\n').find(line=>line.startsWith('function '+name+'('))).join('\n');
const handler=html.match(/\$\('more'\)\.onclick=\(\)=>\{[^}]+\}/)[0];
let active=null,clears=0,createdCards=0;
class Element {
  constructor(tag,text,cls){this.tag=tag;this.textContent=text;this.cls=cls;this.children=[];this.value='';this.checked=false;this.attrs={};if(tag==='article')createdCards++;}
  append(...items){this.children.push(...items);}
  replaceChildren(...items){if(this.tag==='cards')clears++;this.children=items;}
  setAttribute(key,value){this.attrs[key]=value;}
  focus(){active=this;}
}
const elements={},$=id=>elements[id]||(elements[id]=new Element(id));
const entries=Array.from({length:65},(_,i)=>({id:String(i),name:'Entry '+String(i).padStart(2,'0'),search:i<5?'small':'large',categories:['Storage'],type:'mod',edition:'Java',favorite:false}));
const ctx={$: $,entries,filtered:[],limit:30,selected:new Set(),catalogueState:'ready',node:(...args)=>new Element(...args),normalizeSearch:v=>v,updateFilterLink(){},show(){}};
vm.createContext(ctx);vm.runInContext(source+'\n'+handler,ctx);ctx.render();
const cards=$('cards'),first=cards.children[0],details=i=>cards.children[i].children[1].children.at(-1).children[0],compare=i=>cards.children[i].children[1].children.at(-1).children[1];
compare(0).onclick();const before=createdCards,initialClears=clears;
$('more').onclick();
assert.equal(cards.children[0],first,'existing card was recreated');
assert.equal(cards.children.length,60);assert.equal(createdCards-before,30);
assert.equal(clears,initialClears);assert.equal(active,details(30));
assert.equal(compare(0).attrs['aria-pressed'],'true');
$('more').onclick();
assert.equal(cards.children.length,65);assert.equal(createdCards-before,35);
assert.equal(clears,initialClears);assert.equal(active,details(60));
assert.equal($('more').hidden,true);
assert.deepEqual(cards.children.map(c=>c.children[1].children[1].textContent),entries.map(e=>e.name));
$('search').value='small';ctx.limit=30;ctx.render();
assert.equal(cards.children.length,5);assert.equal($('more').hidden,true);assert.equal(compare(0).attrs['aria-pressed'],'true');
$('search').value='large';ctx.limit=30;ctx.render();
$('search').value='small';$('more').onclick();
assert.equal(cards.children.length,5,'a changed filter must not append stale cards');
assert.equal(cards.children[0].children[1].children[1].textContent,entries[0].name);
console.log('PASS append-only pagination: 35 new cards, 30 retained, last-page focus, selections, ordering and changed-filter fallback');
