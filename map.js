
(async function(){

const get=async f=>{
  const r=await fetch(f,{cache:'no-cache'});
  if(!r.ok)throw Error(f+' unavailable');
  return r.json()
};

const [hotels,pending]=await Promise.all([
  get('./locations.json'),
  get('./pending.json')
]);

const $=id=>document.getElementById(id);

const map=new maplibregl.Map({
  container:'dn-map',
  style:'https://tiles.openfreemap.org/styles/liberty',
  center:[0,20],
  zoom:1.2,
  maxZoom:18,
  renderWorldCopies:false
});

map.addControl(
  new maplibregl.NavigationControl({showCompass:false}),
  'top-right'
);

const split=s=>s.split('|');

const indian=split('Maldives|Mauritius|Seychelles|Réunion|Comoros|Mayotte|Madagascar|Sri Lanka');

const middle=split('United Arab Emirates|Oman|Qatar|Bahrain|Saudi Arabia|Kuwait|Jordan|Israel|Palestinian Territories|Lebanon|Iraq|Iran|Syria|Yemen');

const caribbean=split('Anguilla|Antigua & Barbuda|Aruba|Bahamas|Barbados|British Virgin Islands|Caribbean Netherlands|Cayman Islands|Cuba|Curaçao|Dominica|Dominican Republic|Grenada|Guadeloupe|Haiti|Jamaica|Martinique|Montserrat|Puerto Rico|Sint Maarten|St. Barthélemy|St. Kitts & Nevis|St. Lucia|St. Martin|St. Vincent & Grenadines|Trinidad & Tobago|Turks & Caicos Islands|U.S. Virgin Islands');

function travel(d){
  return indian.includes(d.country)?'Indian Ocean':
    middle.includes(d.country)?'Middle East':
    caribbean.includes(d.country)?'Caribbean':
    ['North America','South America'].includes(d.continent)?'Americas':
    d.continent
}

function regionName(name){
  return name==='Paris & surroundings'?'Paris':name
}

// Approximate destination centers.
const centers={
  'Europe':[15,50],
  'Asia':[105,32],
  'Middle East':[48,26],
  'Indian Ocean':[65,-9],
  'Africa':[20,0],
  'Americas':[-85,15],
  'Caribbean':[-70,18],
  'Oceania':[145,-25],
  'France':[2.3,46.6],
  'United Kingdom':[-2,54],
  'Netherlands':[5.3,52.1],
  'Poland':[19.2,52],
  'Germany':[10.4,51],
  'Italy':[12.5,42.5],
  'Greece':[22,39],
  'Japan':[138,37],
  'Maldives':[73.2,3.2],
  'Seychelles':[55.45,-4.65],
  'Mauritius':[57.5,-20.2],
  'Amsterdam':[4.9,52.37],
  'Auschwitz':[19.2,50.03],
  'South of France':[6.1,43.6],
  'Kasteel de Haar':[4.99,52.12],
  'Keukenhof':[4.55,52.27],
  'Kraków':[19.94,50.06],
  'Zakopane':[19.95,49.3],
  'Colmar':[7.36,48.08],
  'Strasbourg':[7.75,48.58],
  'Reims':[4.03,49.26],
  'Paris':[2.35,48.86],
  'London':[-.12,51.51],
  'Kaatsheuvel':[5.05,51.65],
  'Brühl':[6.88,50.8],
  'Santorini':[25.46,36.4],
  'Puglia':[17.1,40.9]
};

const valid=c=>
  Array.isArray(c)&&
  c.length===2&&
  c.every(Number.isFinite);

const norm=s=>String(s||'')
  .normalize('NFD')
  .replace(/[\u0300-\u036f]/g,'')
  .toLowerCase();

const entries=[];

for(const h of hotels){
  if(valid(h.coordinates)&&h.country&&h.continent){
    entries.push({
      id:h.review,
      kind:'hotel',
      title:h.name,
      image:h.image,
      url:h.review,
      location:h.location,
      coordinates:h.coordinates,
      path:[
        travel(h),
        h.country,
        regionName(h.region||h.location||h.country)
      ],
      raw:h
    })
  }
}

function mean(es){
  const cs=es.map(e=>e.coordinates).filter(valid);

  return cs.length?[
    cs.reduce((a,c)=>a+c[0],0)/cs.length,
    cs.reduce((a,c)=>a+c[1],0)/cs.length
  ]:null
}

// Approximate attraction coordinates.
const editorialPlaces=[
  [/disneyland paris|disneyland-paris/,'Disneyland Paris',[2.776,48.872]],
  [/zakrzowek/,'Zakrzówek',[19.914,50.035]],
  [/krakow.*christmas market|krakow-christmas-market/,'Kraków Christmas Market',[19.937,50.0617]],
  [/efteling/,'Efteling',[5.048,51.65]],
  [/phantasialand/,'Phantasialand',[6.88,50.80]]
];

function editorialPlace(a,d,path){
  if(path.length<3){
    return {
      name:null,
      coordinates:null
    }
  }

  const match=editorialPlaces.find(([re])=>
    re.test(norm(a.title+' '+a.url))
  );

  if(match){
    return {
      name:match[1],
      coordinates:d.coordinates||match[2]
    }
  }

  const name=regionName(d.region);

  return {
    name,
    coordinates:d.coordinates||centers[name]||null
  }
}

for(const a of pending){
  if(!['destination_guide','hotel_roundup'].includes(a.category))
    continue;

  for(const d of a.destinations||[]){
    const path=d.scope==='world'?[]:[
      travel(d),
      d.country,
      regionName(d.region)
    ].filter(Boolean);

    const place=editorialPlace(a,d,path);

    entries.push({
      editorialName:place.name,
      id:a.url,
      kind:a.category==='hotel_roundup'?'roundup':'guide',
      title:a.title,
      image:a.image,
      url:a.url,
      path,
      coordinates:place.coordinates,
      location:path.slice(1).reverse().join(', '),
      raw:a
    })
  }
}

const tagNames=[
  'Honeymoon destinations',
  'City trips',
  'Resort stays',
  'Countryside stays',
  'Wellness & spa',
  'Winter destinations',
  'Theme parks',
  'Unique stays'
];

const tagKey=s=>norm(s)
  .replace(/[-_]/g,' ')
  .replace(/\band\b/g,'&')
  .replace(/\s+/g,' ')
  .trim();

const aliases={
  'honeymoon destinations':['honeymoon','honeymoon escapes'],
  'city trips':['city trip'],
  'theme parks':['theme park','disney'],
  'unique stays':['unique hotels']
};

const activeTags=new Set();

function tagMatch(e,name){
  const key=tagKey(name);
  const values=[key,...(aliases[key]||[])];

  const tags=Array.isArray(e.raw.metadata)?
    e.raw.metadata:[];

  return tags.some(t=>values.includes(tagKey(t)))
}

function tripMatch(e){
  return !activeTags.size||
    [...activeTags].some(t=>tagMatch(e,t))
}

let filter='all',
  query='',
  path=[],
  markers=[],
  popup=null,
  programmatic=false,
  ready=false;

const unique=es=>
  [...new Map(es.map(e=>[e.id,e])).values()];

const prefix=(p,q)=>
  p.every((v,i)=>q[i]===v);

function eligible(e){
  return tripMatch(e)&&
    (filter==='all'||
      (filter==='hotel'?e.kind!=='guide':e.kind==='guide'))&&
    (!query||norm([
      e.title,
      e.location,
      ...e.path,
      JSON.stringify(e.raw.metadata||'')
    ].join(' ')).includes(query))
}

function scope(){
  return entries.filter(e=>
    eligible(e)&&prefix(path,e.path)
  )
}

function label(es){
  const u=unique(es);
  const h=u.filter(e=>e.kind==='hotel').length;
  const g=u.filter(e=>e.kind==='guide').length;
  const r=u.length-h-g;

  return [
    h&&h+' hotel'+(h===1?'':'s'),
    g&&g+' guide'+(g===1?'':'s'),
    r&&r+' roundup'+(r===1?'':'s')
  ].filter(Boolean).join(' · ')
}

function groups(p=path){
  const es=entries.filter(e=>
    eligible(e)&&prefix(p,e.path)
  );

  const by=new Map();

  for(const e of es){
    if(e.path.length<=p.length){
      if(e.kind==='hotel'){
        by.set(e.id,{
          name:e.title,
          items:[e],
          leaf:true,
          coordinates:e.coordinates
        })
      }else if(p.length===3&&valid(e.coordinates)){
        const k='editorial:'+e.editorialName;

        if(!by.has(k)){
          by.set(k,{
            name:e.editorialName+
              (e.editorialName===p[p.length-1]?' guides':''),
            place:e.editorialName,
            items:[],
            editorial:true,
            coordinates:e.coordinates
          })
        }

        by.get(k).items.push(e)
      }

      continue
    }

    const n=e.path[p.length];

    if(!by.has(n)){
      by.set(n,{
        name:n,
        items:[],
        path:[...p,n]
      })
    }

    by.get(n).items.push(e)
  }

  return [...by.values()].map(g=>({
    ...g,
    coordinates:g.coordinates||centers[g.name]||mean(g.items)
  }))
}

function node(tag,cls,text){
  const e=document.createElement(tag);

  if(cls)e.className=cls;
  if(text)e.textContent=text;

  return e
}

function photo(e){
  const im=node('img');

  im.alt='';
  im.loading='lazy';

  if(e?.image){
    im.src=e.image.replace(/format=\d+w/,'format=300w')
  }

  return im
}

function link(e){
  const a=node('a');

  a.href=e.url;
  a.target='_blank';
  a.rel='noopener';

  return a
}

function show(e){
  popup?.remove();

  const c=node('div','dn-popup');

  c.append(
    photo(e),
    node('h2','',e.title),
    node('p','',e.location)
  );

  const a=link(e);

  a.textContent='Read my review ↗';
  c.append(a);

  popup=new maplibregl.Popup({
    offset:18,
    maxWidth:'260px'
  })
    .setLngLat(e.coordinates)
    .setDOMContent(c)
    .addTo(map)
}

function fly(p){
  path=p;
  popup?.remove();
  draw();

  programmatic=true;
  map.stop();
  programmatic=true;

  if(!p.length){
    map.flyTo({
      center:[0,20],
      zoom:1.2
    });

    return
  }

  const cs=scope()
    .map(e=>e.coordinates)
    .filter(valid);

  if(!cs.length){
    const center=centers[p[p.length-1]];

    if(center){
      map.flyTo({
        center,
        zoom:p.length===1?3:p.length===2?5:10
      })
    }else{
      programmatic=false
    }

    return
  }

  const bounds=new maplibregl.LngLatBounds();

  cs.forEach(c=>bounds.extend(c));

  map.fitBounds(bounds,{
    padding:Math.min(95,map.getContainer().clientWidth/4),
    maxZoom:p.length===1?4:p.length===2?7:13,
    duration:700
  })
}

// Editorial popups with article photography.
function openEditorial(g){
  popup?.remove();

  const c=node('div','dn-popup');

  c.append(node('h2','','Explore '+g.place));

  const items=unique(g.items);
  const list=node('div');

  list.style.cssText=
    'max-height:300px;overflow-y:auto';

  for(const e of items){
    const a=link(e);

    a.style.cssText=
      'display:flex;align-items:center;gap:10px;padding:10px 0;border-top:1px solid #e6e1d7;text-decoration:none;color:#252525';

    if(e.image){
      const im=photo(e);

      im.style.cssText=
        'width:68px;height:68px;object-fit:cover;flex-shrink:0;border-radius:3px';

      a.append(im)
    }

    const text=node('div');

    text.style.cssText='flex:1;min-width:0';

    const type=node(
      'small',
      '',
      e.kind==='guide'?'Travel guide':'Hotel roundup'
    );

    type.style.cssText=
      'display:block;color:#666;font:11px Arial;margin-bottom:4px';

    const title=node('strong','',e.title+' ↗');

    title.style.cssText=
      'font:normal 14px Georgia;line-height:1.35';

    text.append(type,title);
    a.append(text);
    list.append(a)
  }

  c.append(list);

  popup=new maplibregl.Popup({
    maxWidth:'320px'
  })
    .setLngLat(g.coordinates)
    .setDOMContent(c)
    .addTo(map)
}

function select(g){
  if(g.mixed){
    openMixed(g);
    return
  }

  if(g.editorial){
    openEditorial(g);
    return
  }

  if(g.cluster){
    openCluster(g);
    return
  }

  if(g.leaf){
    map.stop();
    programmatic=true;

    map.flyTo({
      center:g.coordinates,
      zoom:15
    });

    show(g.items[0])
  }else{
    fly(g.path)
  }
}

// V10G: cluster nearby markers instead of
// extending their lines across the map.
function clusterGroups(gs){
  const out=gs.filter(g=>valid(g.coordinates));

  const width=150;
  const height=path.length===1?42:145;

  for(let changed=true;changed;){
    changed=false;

    outer:
    for(let i=0;i<out.length;i++){
      for(let j=i+1;j<out.length;j++){
        const a=out[i];
        const b=out[j];

        const p=map.project(a.coordinates);
        const q=map.project(b.coordinates);

        if(
          Math.abs(p.x-q.x)>=width||
          Math.abs(p.y-q.y)>=height
        ){
          continue
        }

        const members=[
          ...(a.members||[a]),
          ...(b.members||[b])
        ];

        const items=unique(
          members.flatMap(m=>m.items)
        );

        const onlyHotels=members.every(m=>m.leaf);
        const coordinates=mean(members);

        out.splice(j,1);

        out.splice(i,1,{
          members,
          items,
          coordinates,
          cluster:onlyHotels,
          mixed:!onlyHotels,
          name:members.length+
            (
              onlyHotels?' nearby hotels':
              path.length===1?' countries':
              path.length===3?' nearby places':
              ' destinations'
            )
        });

        changed=true;
        break outer
      }
    }
  }

  return out
}

// Mixed destination clusters.
function openMixed(g){
  popup?.remove();

  const c=node('div','dn-popup dn-cluster-list');

  c.append(node('h2','',g.name));

  const list=node('div');

  list.style.cssText=
    'max-height:300px;overflow:auto';

  for(const m of g.members){
    const b=node(
      'button',
      '',
      m.name+' · '+label(m.items)
    );

    b.type='button';
    b.onclick=()=>select(m);

    list.append(b)
  }

  c.append(list);

  popup=new maplibregl.Popup({
    maxWidth:'300px'
  })
    .setLngLat(g.coordinates)
    .setDOMContent(c)
    .addTo(map)
}

// Nearby hotel clusters.
function openCluster(g){
  popup?.remove();

  const z=map.getZoom();

  const points=g.items.map(e=>
    map.project(e.coordinates)
  );

  const spread=
    Math.max(...points.map(p=>p.x))-
    Math.min(...points.map(p=>p.x))+
    Math.max(...points.map(p=>p.y))-
    Math.min(...points.map(p=>p.y));

  if(z<16&&spread>1){
    map.stop();
    programmatic=true;

    map.flyTo({
      center:g.coordinates,
      zoom:Math.min(17,z+2)
    });

    return
  }

  const c=node('div','dn-popup dn-cluster-list');

  c.append(node('h2','',g.name));

  for(const e of g.items){
    const b=node('button','',e.title);

    b.onclick=()=>select({
      leaf:true,
      coordinates:e.coordinates,
      items:[e]
    });

    c.append(b)
  }

  popup=new maplibregl.Popup({
    maxWidth:'280px'
  })
    .setLngLat(g.coordinates)
    .setDOMContent(c)
    .addTo(map)
}

function draw(){
  if(!ready)return;

  markers.forEach(m=>m.remove());
  markers=[];

  const list=$('dn-hotel-list');
  const crumb=$('dn-crumb');
  const articles=$('dn-articles');

  list.replaceChildren();
  crumb.replaceChildren();
  articles.replaceChildren();

  ['World',...path].forEach((n,i)=>{
    const b=node('button','',n);

    b.type='button';
    b.onclick=()=>fly(path.slice(0,i));

    if(i===path.length){
      b.setAttribute('aria-current','page')
    }

    crumb.append(b);

    if(i<path.length){
      crumb.append(node('span','','›'))
    }
  });

  const gs=groups();

  for(const g of gs){
    if(g.editorial)continue;

    const rep=
      g.items.find(e=>e.kind==='hotel')||
      g.items[0];

    const b=node('button');

    b.type='button';

    b.append(
      photo(rep),
      node('strong','',g.name),
      node('small','',g.leaf?rep.location:label(g.items))
    );

    b.onclick=()=>select(g);

    list.append(b)
  }

  // V10G: Polaroids for hotels AND travel guides.
  for(const g of clusterGroups(gs)){
    const hs=unique(
      g.items.filter(e=>e.kind==='hotel')
    );

    const rep=
      hs.find(e=>e.image)||
      g.items.find(e=>e.image)||
      g.items[0];

    const count=unique(g.items).length;

    const polaroid=
      path.length!==1&&!!rep?.image;

    const el=node('button','dn-marker');

    el.type='button';

    el.setAttribute(
      'aria-label',
      g.name+', '+label(g.items)
    );

    if(polaroid){
      const card=node(
        'span',
        'dn-photo'+(count>1?' dn-stack':'')
      );

      card.append(
        photo(rep),
        node(
          'span',
          'dn-name',
          (!hs.length&&!g.mixed?'▤ ':'')+g.name
        )
      );

      if(count>1){
        card.append(
          node('span','dn-count',String(count))
        )
      }

      el.append(card)
    }else{
      const pill=node(
        'span',
        'dn-pill',
        (!hs.length&&!g.mixed?'▤  ':'')+g.name
      );

      if(count>1){
        pill.append(
          node('b','',String(count))
        )
      }

      el.append(pill)
    }

    // Fixed short marker lines.
    const line=node('span','dn-line');

    line.style.height='19px';

    el.append(
      line,
      node('span','dn-dot')
    );

    el.onclick=e=>{
      e.stopPropagation();
      select(g)
    };

    markers.push(
      new maplibregl.Marker({
        element:el,
        anchor:'bottom',
        offset:[0,6]
      })
        .setLngLat(g.coordinates)
        .addTo(map)
    )
  }

  // Broader guides remain under Explore further.
  const editorial=unique(
    scope().filter(e=>
      e.kind!=='hotel'&&
      (query||e.path.length===path.length)
    )
  );

  for(const e of editorial){
    const a=link(e);

    a.append(
      photo(e),
      node('strong','',e.title),
      node(
        'small',
        '',
        e.kind==='guide'?'Travel guide ↗':'Hotel roundup ↗'
      )
    );

    articles.append(a)
  }

  $('dn-editorial').hidden=!editorial.length;

  $('dn-status').textContent=
    label(scope())||'No matching content'
}

function autoPath(){
  const z=map.getZoom();
  const c=map.getCenter();

  const depth=z<2.5?0:z<4.4?1:z<7.5?2:3;

  let p=[];

  for(let i=0;i<depth;i++){
    const gs=groups(p).filter(g=>
      !g.leaf&&!g.editorial&&valid(g.coordinates)
    );

    if(!gs.length)break;

    gs.sort((a,b)=>{
      const dist=g=>Math.hypot(
        (g.coordinates[0]-c.lng)*
          Math.cos(c.lat*Math.PI/180),
        g.coordinates[1]-c.lat
      );

      return dist(a)-dist(b)
    });

    p=gs[0].path
  }

  return p
}

map.on('load',()=>{
  ready=true;
  draw()
});

map.on('moveend',()=>{
  if(!ready)return;

  if(programmatic){
    programmatic=false;
    draw();
    return
  }

  const next=autoPath();

  if(next.join('|')!==path.join('|')){
    path=next;
    popup?.remove()
  }

  draw()
});

// Content filters.
$('dn-filters').addEventListener('click',e=>{
  const b=e.target.closest('button[data-filter]');

  if(!b)return;

  filter=b.dataset.filter;

  for(const x of $('dn-filters').querySelectorAll('button')){
    x.setAttribute('aria-pressed',String(x===b))
  }

  while(path.length&&!scope().length){
    path.pop()
  }

  draw()
});

// Search autocomplete.
const input=$('dn-search');
const results=$('dn-suggestions');

let choices=[];

function closeSearch(){
  results.hidden=true;
  input.setAttribute('aria-expanded','false')
}

function search(){
  const q=norm(input.value.trim());

  results.replaceChildren();
  choices=[];

  if(!q){
    closeSearch();
    return
  }

  const pool=entries.filter(e=>
    tripMatch(e)&&
    (filter==='all'||
      (filter==='hotel'?e.kind!=='guide':e.kind==='guide'))
  );

  const dest=new Map();

  for(const e of pool){
    for(let i=0;i<e.path.length;i++){
      const p=e.path.slice(0,i+1);
      const name=p[i];

      if(norm(name).includes(q)){
        dest.set(p.join('|'),{
          name,
          path:p,
          detail:p.slice(0,-1).reverse().join(' · ')
        })
      }
    }
  }

  const ds=[...dest.values()].sort((a,b)=>
    Number(norm(b.name)===q)-
    Number(norm(a.name)===q)
  );

  function section(title,items){
    if(!items.length)return;

    results.append(
      node('div','dn-search-heading',title)
    );

    for(const item of items.slice(0,8)){
      const b=node('button','dn-result');

      b.type='button';

      b.append(
        node('strong','',item.name),
        node('small','',item.detail||'')
      );

      b.onclick=()=>choose(item);

      results.append(b);
      choices.push(item)
    }
  }

  section('Destinations',ds);

  const matches=unique(
    pool.filter(e=>
      norm([
        e.title,
        e.location,
        ...e.path
      ].join(' ')).includes(q)
    )
  );

  section(
    'Hotels',
    matches.filter(e=>e.kind==='hotel').map(e=>({
      name:e.title,
      detail:e.location,
      entry:e
    }))
  );

  section(
    'Travel guides & roundups',
    matches.filter(e=>e.kind!=='hotel').map(e=>({
      name:e.title,
      detail:e.location,
      entry:e
    }))
  );

  if(!choices.length){
    results.append(
      node('div','dn-search-heading','No matching results')
    )
  }

  results.hidden=false;
  input.setAttribute('aria-expanded','true')
}

function choose(item){
  closeSearch();

  query='';
  input.value=item.name;

  if(item.path){
    fly(item.path);
    return
  }

  const e=item.entry;

  if(e.kind==='hotel'){
    path=e.path;
    draw();

    select({
      leaf:true,
      coordinates:e.coordinates,
      items:[e]
    })
  }else{
    fly(e.path);

    if(valid(e.coordinates)){
      openEditorial({
        place:e.editorialName||e.path[e.path.length-1],
        coordinates:e.coordinates,
        items:[e]
      })
    }else{
      $('dn-editorial').scrollIntoView({
        block:'nearest'
      })
    }
  }
}

input.addEventListener('input',search);
input.addEventListener('focus',search);

input.addEventListener('keydown',e=>{
  if(e.key==='Escape'){
    closeSearch()
  }

  if(e.key==='Enter'&&choices.length&&!results.hidden){
    e.preventDefault();
    choose(choices[0])
  }

  if(e.key==='ArrowDown'&&!results.hidden){
    e.preventDefault();
    results.querySelector('button')?.focus()
  }
});

document.addEventListener('click',e=>{
  if(!e.target.closest('#dn-search-wrap')){
    closeSearch()
  }
});

// Trip-type filters.
const toggle=$('dn-tag-toggle');
const panel=$('dn-tag-panel');
const options=$('dn-tag-options');

function updateTags(){
  toggle.textContent=activeTags.size?
    'Filters ('+activeTags.size+')':
    'Filters';

  for(const b of options.querySelectorAll('button')){
    b.setAttribute(
      'aria-pressed',
      String(activeTags.has(b.dataset.tag))
    )
  }

  popup?.remove();

  while(path.length&&!scope().length){
    path.pop()
  }

  draw();

  if(input.value&&!results.hidden){
    search()
  }
}

for(const name of tagNames){
  const b=node('button','dn-tag-option',name);

  b.type='button';
  b.dataset.tag=name;
  b.setAttribute('aria-pressed','false');

  b.onclick=()=>{
    activeTags.has(name)?
      activeTags.delete(name):
      activeTags.add(name);

    updateTags()
  };

  options.append(b)
}

toggle.onclick=()=>{
  panel.hidden=!panel.hidden;

  toggle.setAttribute(
    'aria-expanded',
    String(!panel.hidden)
  )
};

$('dn-tag-clear').onclick=()=>{
  activeTags.clear();
  updateTags()
};

const reveal=()=>
  $('dn-loading').classList.add('dn-ready');

map.once('idle',reveal);

setTimeout(reveal,8000);

if(window.ResizeObserver){
  new ResizeObserver(()=>map.resize())
    .observe($('dn-map'))
}

})().catch(e=>{
  console.error(e);

  document.getElementById('dn-loading').textContent=
    'The map could not load. Please refresh to try again.'
});
