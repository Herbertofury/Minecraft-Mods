'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const names=['comparisonState','render'];
const source=names.map(name=>html.split('\n').find(line=>line.startsWith('function '+name+'('))).join('\n');
const clearHandler=html.split("$('clearcompare').onclick=")[1].split(";$('compare').onclick=")[0];
assert(source.includes('function render('));
let active=null,clears=0;
class Element {
 constructor(tag,text,cls){this.tag=tag;this.textContent=text;this.cls=cls;this.children=[];this.value='';this.checked=false;this.attrs={};}
 append(...items){this.children.push(...items);}
 replaceChildren(...items){if(this.tag==='cards'){clears++;active=null;}this.children=items;}
 setAttribute(k,v){this.attrs[k]=v;}
 focus(){active=this;}
 querySelectorAll(selector){assert.equal(selector,'.actions button[aria-pressed="true"]');return this.children.map(card=>card.children[1]?.children.at(-1)?.children[1]).filter(button=>button?.attrs['aria-pressed']==='true');}
}
const elements={};const $=id=>elements[id]||(elements[id]=new Element(id));
const entries=['Alpha','Bravo','Charlie','Delta'].map((name,id)=>({id:String(id),name,search:name.toLowerCase(),categories:['Storage'],type:'mod',edition:'Java',favorite:false}));
const ctx={$: $,entries,filtered:[],limit:30,selected:new Set(),catalogueState:'ready',node:(...args)=>new Element(...args),normalizeSearch:v=>v,updateFilterLink(){},show(){throw Error('compare must not open detail');}};
vm.createContext(ctx);vm.runInContext(source+"\n$('clearcompare').onclick="+clearHandler,ctx);ctx.render();
const compareButton=i=>$('cards').children[i].children[1].children.at(-1).children[1];
const buttons=entries.map((_,i)=>compareButton(i)),initialClears=clears;
function activate(i){active=buttons[i];active.onclick();assert.equal(active,buttons[i],'activation replaced the focused card');assert.equal(compareButton(i),buttons[i],'card identity changed');assert.equal(clears,initialClears,'selection rebuilt the grid');}
activate(0);assert.equal(buttons[0].textContent,'Selected');assert.equal(buttons[0].attrs['aria-pressed'],'true');
activate(1);assert.equal($('compare').disabled,false);activate(2);assert.equal($('comparecount').textContent,'3 of 3 selected');
activate(3);assert.equal(buttons[3].attrs['aria-pressed'],'false');assert.equal(buttons[3].textContent,'Compare');assert.match($('comparecount').textContent,/Deselect one/);assert.equal(ctx.selected.size,3);
activate(1);assert.equal(buttons[1].textContent,'Compare');assert.equal(buttons[1].attrs['aria-pressed'],'false');assert.equal($('comparecount').textContent,'2 of 3 selected');
activate(3);assert.equal(buttons[3].textContent,'Selected');assert.deepEqual([...ctx.selected],['0','2','3']);
activate(0);activate(2);activate(3);assert.equal($('comparebar').hidden,true);assert.equal($('compare').disabled,true);
ctx.render();assert.equal($('cards').children.length,4);assert.equal(compareButton(3).attrs['aria-pressed'],'false');
const grid=$('cards'),clear=$('clearcompare');
compareButton(0).onclick();compareButton(2).onclick();
const first=compareButton(0),third=compareButton(2),clearCount=clears;
clear.focus();clear.onclick();
assert.equal(clears,clearCount,'Clear rebuilt unchanged result grid');
assert.equal(compareButton(0),first);
assert.equal(compareButton(2),third);
assert.equal(active,first,'Clear must return focus to a previously selected visible card');
assert.equal(first.attrs['aria-pressed'],'false');assert.equal(third.attrs['aria-pressed'],'false');
assert.equal(ctx.selected.size,0);assert.equal($('comparebar').hidden,true);
compareButton(1).onclick();$('search').value='alpha';ctx.render();
const filteredCard=compareButton(0),filteredClears=clears;
clear.focus();clear.onclick();
assert.equal(active,$('search'),'Clear must return focus to search if selected cards are filtered out');
assert.equal(clears,filteredClears);assert.equal(compareButton(0),filteredCard);
assert.equal(ctx.selected.size,0);assert.equal($('comparebar').hidden,true);
console.log('PASS compare selection and Clear preserve card identity, focus, three-item limit, aria state and filtered-out fallback');
