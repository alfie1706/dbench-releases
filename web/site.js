const byId = id => document.getElementById(id);
const theme = document.documentElement;
try {
  const saved = localStorage.getItem('dbench-theme');
  if (['light','dark'].includes(saved)) theme.dataset.theme = saved;
} catch {}
byId('theme').onclick = () => {
  const current = theme.dataset.theme || (matchMedia('(prefers-color-scheme:light)').matches ? 'light' : 'dark');
  theme.dataset.theme = current === 'dark' ? 'light' : 'dark';
  try { localStorage.setItem('dbench-theme',theme.dataset.theme); } catch {}
};
const glyphs = {
  power: 'M12 2v10 M6.3 5.7a9 9 0 1 0 11.4 0',
  switch: 'M2 6h20v12H2Z M5 10h2m2 0h2m2 0h2m2 0h2M5 14h.3m3 0h.3M17 14h2',
  waveform:'M1 12h4l3-9 4 18 4-15 3 6h4',
  download:'M12 2v13m-5-5 5 5 5-5M3 15v5h18v-5',
  sliders:'M2 6h4m4 0h12M2 12h12m4 0h4M2 18h5m4 0h11M6 4h4v4H6zM14 10h4v4h-4zM7 16h4v4H7z',
  monitor:'M2 3h20v14H2zM12 17v4m-5 0h10M7 6v8m5-8v8m5-8v8',
  module:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'
};
const systems = {'macos-aarch64':'Mac · Apple silicon','windows-x86_64':'Windows · x64','macos-x86_64':'Mac · Intel'};
function element(tag, text, cls) {
  const node=document.createElement(tag);
  if (text) node.textContent=text;
  if (cls) node.className=cls;
  return node;
}
function card([id,m]) {
  const a=element('article'), meta=element('div',null,'meta');
  const icon=document.createElementNS('http://www.w3.org/2000/svg','svg');
  icon.setAttribute('viewBox','0 0 24 24');
  icon.setAttribute('aria-hidden','true');
  const path=document.createElementNS(icon.namespaceURI,'path');
  path.setAttribute('d',Object.hasOwn(glyphs,m.icon)?glyphs[m.icon]:glyphs.module);
  icon.append(path);
  meta.append(icon,element('small',m.targets?'Released':'Preview'));
  a.append(meta,element('h3',m.name),element('p',m.description));
  for(const [target,version] of Object.entries(m.targets||{})){
    const link=element('a',systems[target]+' · v'+version+' ↗');
    link.href='https://github.com/alfie1706/dbench-releases/releases/tag/'+id+'-v'+version+'-'+target;
    a.append(link);
  }
  return a;
}
function show({modules,desktop}) {
  if (desktop.version) {
    const list=byId('downloads');
    list.replaceChildren();
    for (const [key,label] of Object.entries(systems)) {
      if (!desktop[key]) continue;
      const link=element('a',label+' ↓','cta');
      link.href=desktop[key];
      list.append(link);
    }
    list.append(element('small','d&bench v'+desktop.version));
  }
  const entries=Object.entries(modules).sort((a,b)=>Number(!!b[1].targets)-Number(!!a[1].targets)||a[1].name.localeCompare(b[1].name));
  const render=()=>{
    const q=byId('query').value.trim().toLowerCase();
    const result=entries.filter(([id,m])=>[id,m.name,m.description].join(' ').toLowerCase().includes(q));
    byId('count').textContent=result.length;
    byId('cards').replaceChildren(...result.map(card));
    byId('status').textContent=!result.length?'No matching modules. Try a device name or task.':
      q?result.length+(result.length===1?' matching module':' matching modules'):
      entries.some(([,m])=>m.targets)?'Choose your platform to get a module and its signed descriptor. Preview modules have no public download yet.':
      'Preview the tools below. Downloads will appear here when the first release is published.';
  };
  byId('query').oninput=render;
  render();
}
fetch('./index.json').then(res=>{if(!res.ok) throw Error();return res.json()}).then(show).catch(()=>{
  byId('status').textContent='The catalogue could not be loaded. Refresh or visit Releases.';
});
