'use client';
import { useEffect, useRef, useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const ICON: Record<string, string> = { 'South Indian': '🥞', Biryani: '🍛', 'North Indian': '🫓', Chinese: '🍜', Italian: '🍕', Desserts: '🍮' };
type Dish = { id: string; name: string; price: number; eta: number };
type Place = { id: string; name: string; city: string; area: string; cuisine: string; rating: number; is_open: boolean; dishes: Dish[] };
type Cart = { total: number; items: { dish_id: string; name: string; quantity: number; subtotal: number }[] };
type Message = { me?: boolean; text: string; at: string; tools?: string[] };
const now = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

export default function Home() {
  const [profile, setProfile] = useState({ diet: 'veg', city: 'Bengaluru', allergens: '', budget: 500 });
  const [token, setToken] = useState('');
  const [f, setF] = useState({ q: '', cuisine: '', price: '', veg: false });
  const [places, setPlaces] = useState<Place[]>([]);
  const [state, setState] = useState('Loading restaurants…');
  const [cart, setCart] = useState<Cart>({ total: 0, items: [] });
  const [log, setLog] = useState<Message[]>([]);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState('');
  const [favs, setFavs] = useState<string[]>([]);
  const end = useRef<HTMLDivElement>(null);

  async function api(path: string, body?: object, t = token) {
    const r = await fetch(API + path, { method: body ? 'POST' : 'GET', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${t}` }, body: body && JSON.stringify(body) });
    const j = await r.json();
    if (!r.ok) throw new Error(typeof j.detail === 'string' ? j.detail : 'Check your input');
    return j;
  }
  useEffect(() => { try { setFavs(JSON.parse(localStorage.getItem('favs') || '[]')); } catch {} }, []);
  // A profile change creates a fresh user, so cart and chat reset with it.
  useEffect(() => {
    const id = setTimeout(async () => {
      try {
        const j = await api('/api/eval/token', { ...profile, allergens: profile.allergens.split(',').filter(x => x.trim()) });
        setToken(j.token); setCart({ total: 0, items: [] }); setLog([]);
      } catch { setState('Cannot reach the backend. Start it on port 8000, then reload.'); }
    }, 400);
    return () => clearTimeout(id);
  }, [profile]);
  useEffect(() => {
    if (!token) return;
    const p = new URLSearchParams({ q: f.q, cuisine: f.cuisine, veg: String(f.veg), city: profile.city });
    if (f.price) p.set('max_price', f.price);
    let live = true;
    setState('Loading restaurants…');
    api('/api/restaurants?' + p).then(x => { if (live) { setPlaces(x); setState(x.length ? '' : 'No matches. Clear a filter or change city.'); } }).catch(e => live && setState(e.message));
    return () => { live = false; };
  }, [token, f, profile.city]);
  useEffect(() => {
  end.current?.scrollIntoView({ block: 'nearest' });
}, [log]);

  async function send(message: string) {
    if (!message.trim() || busy || !token) return;
    setBusy(true); setText(''); setLog(l => [...l, { me: true, text: message, at: now() }]);
    try {
      const j = await api('/api/chat', { message });
      setCart(j.cart); setLog(l => [...l, { text: j.reply, tools: j.tools, at: now() }]);
    } catch (e) { setLog(l => [...l, { text: (e as Error).message, at: now() }]); }
    setBusy(false);
  }
  async function change(dish_id: string, quantity: number) {
    try { setCart(await api('/api/cart', { dish_id, quantity })); } catch (e) { alert((e as Error).message); }
  }
  function fav(id: string) {
    const next = favs.includes(id) ? favs.filter(x => x !== id) : [...favs, id];
    setFavs(next); try { localStorage.setItem('favs', JSON.stringify(next)); } catch {}
  }

  return <>
    <nav><b>🧞 TWIGGY GENIE</b><span><a href="#explore">Explore</a><a href="#genie">AI Genie</a><a href="#why">Why Twiggy</a></span></nav>
    <header>
      <div className="eyebrow">✦ Your personal food universe</div>
      <h1>Discover Your Next Delicious Obsession.</h1>
      <p>Meet your food companion. Find restaurants, explore flavours and get exactly what you’re craving.</p>
      <div className="row"><a href="#explore"><button>Explore Restaurants</button></a><a href="#genie"><button className="alt">Ask Twiggy Genie</button></a></div>
    </header>
    <section className="row profile">
      <select aria-label="City" value={profile.city} onChange={e => setProfile({ ...profile, city: e.target.value })}><option>Bengaluru</option><option>Mumbai</option></select>
      <select aria-label="Diet" value={profile.diet} onChange={e => setProfile({ ...profile, diet: e.target.value })}><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select>
      <input aria-label="Allergens" placeholder="Allergens, e.g. nuts, dairy" value={profile.allergens} onChange={e => setProfile({ ...profile, allergens: e.target.value })} />
      <label>Budget ₹ <input type="number" min="1" value={profile.budget} onChange={e => setProfile({ ...profile, budget: Number(e.target.value) || 1 })} /></label>
    </section>
    <section id="explore">
      <div className="section-head"><div><div className="eyebrow" style={{background:'#f0e8ff',color:'#6035b5',border:0}}>✦ Made for your cravings</div><h2>Find your flavour.</h2><p>Explore curated demo restaurants and discover something delicious.</p></div><p><small>Demo catalogue · Not live restaurant listings</small></p></div>
      <div className="chips">{['South Indian','Biryani','North Indian','Chinese','Italian','Desserts'].map(c => <button key={c} className={f.cuisine===c?'active':''} onClick={() => setF({...f,cuisine:f.cuisine===c?'':c})}>{ICON[c]} {c}</button>)}</div>
      <div className="row">
        <input aria-label="Search" placeholder="Restaurant, area or dish" value={f.q} onChange={e => setF({ ...f, q: e.target.value })} />
        <select aria-label="Cuisine" value={f.cuisine} onChange={e => setF({ ...f, cuisine: e.target.value })}><option value="">All cuisines</option>{Object.keys(ICON).map(c => <option key={c}>{c}</option>)}</select>
        <select aria-label="Price" value={f.price} onChange={e => setF({ ...f, price: e.target.value })}><option value="">Any price</option><option value="150">Under ₹150</option><option value="300">Under ₹300</option></select>
        <label><input type="checkbox" checked={f.veg} onChange={e => setF({ ...f, veg: e.target.checked })} /> Veg only</label>
      </div>
      <p role="status">{state}</p>
      {!state && <div className="grid">{places.map(p => <article key={p.id}>
        <div className="art"><span>{ICON[p.cuisine] || '🍽️'}</span></div>
        <div>
          <h3>{p.name}</h3>
          <p>{p.cuisine}, {p.area}. ★ {p.rating}. From ₹{Math.min(...p.dishes.map(d => d.price))}{!p.is_open && <b>. Closed now</b>}</p>
          <div className="row"><button onClick={() => setOpen(open === p.id ? '' : p.id)}>{open === p.id ? 'Hide menu' : 'View details'}</button><button className="alt" aria-pressed={favs.includes(p.id)} onClick={() => fav(p.id)}>{favs.includes(p.id) ? '♥ Saved' : '♡ Save'}</button></div>
          {open === p.id && p.dishes.map(d => <div key={d.id} className="dish-row"><span>{d.name}<br/><small>₹{d.price} · {d.eta} min</small></span><button disabled={!p.is_open} onClick={() => change(d.id, 1)}>+ Add</button></div>)}
        </div>
      </article>)}</div>}
    </section>
    <section id="why"><div className="section-head"><div><div className="eyebrow" style={{background:'#f0e8ff',color:'#6035b5',border:0}}>✦ A little food magic</div><h2>More than just a food search.</h2><p>Thoughtful discovery, helpful recommendations and a smooth demo ordering journey.</p></div></div><div className="features"><div className="feature"><span>🧞</span><strong>Conversational Genie</strong><p>Describe a craving in everyday language and get relevant suggestions.</p></div><div className="feature"><span>🥗</span><strong>Diet-aware discovery</strong><p>Set dietary preferences and allergens to filter the sample menu.</p></div><div className="feature"><span>🛍️</span><strong>Smart demo cart</strong><p>Explore menus, manage quantities and preview a simulated checkout.</p></div></div></section>
    <section id="genie" className="two">
      <div className="panel">
        <h2>🧞 Ask Genie</h2>
        <p className="muted">Your conversational food companion · Demo assistant</p>
        <div className="log" aria-live="polite">
          {!log.length && <p>Tell me what you’re craving, then add a dish and check out.</p>}
          {log.map((m, i) => <div key={i} className={'msg' + (m.me ? ' me' : '')}>{m.text}<br /><small>{m.at}{m.tools?.length ? `. Used ${m.tools.join(', ')}` : ''}</small></div>)}
          {busy && <div className="msg">Genie is typing…</div>}<div ref={end} />
        </div>
        <div className="quick">{['Something spicy', 'Veg South Indian under 300', 'Add masala dosa', 'Checkout'].map(s => <button key={s} className="alt" onClick={() => send(s)}>{s}</button>)}<button className="alt" onClick={() => setLog([])}>Clear chat</button></div>
        <form className="chat-form" onSubmit={e => { e.preventDefault(); send(text); }}><input aria-label="Message" style={{ flex: 1 }} value={text} onChange={e => setText(e.target.value)} placeholder="Find pizza under 400" /><button disabled={busy}>Send</button></form>
      </div>
      <aside className="panel">
        <h2>Your cart</h2>
        {!cart.items.length && <p>Your cart is empty. Add a dish from a menu or ask Genie.</p>}
        {cart.items.map(x => <p key={x.dish_id} className="row">{x.name}, ₹{x.subtotal}<button aria-label="Remove one" onClick={() => change(x.dish_id, -1)}>−</button>{x.quantity}<button aria-label="Add one" onClick={() => change(x.dish_id, 1)}>+</button></p>)}
        <h3>Total ₹{cart.total}</h3>
        <button disabled={!cart.items.length} onClick={() => send('checkout')}>Checkout</button>
      </aside>
    </section>
    <footer><div><strong>🧞 TWIGGY GENIE</strong><br/><small>Your cravings. Our magic. One delicious journey.</small></div><small>Build Challenge Demo · Sample restaurant data · No real orders or payments</small></footer>
  </>;
}
