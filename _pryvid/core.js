// Ядро «Повтору»: коли клієнт купить знову. Без сервера, усе рахується в браузері.
(function (root) {
  const DAY = 864e5;
  const median = a => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };

  // Крива «ще не повернувся»: Каплан — Маєр. obs = [{t, d}], d = 1 — купив знову, 0 — поки чекаємо
  function km(obs) {
    const s = [...obs].sort((a, b) => a.t - b.t || b.d - a.d); let n = s.length, S = 1; const ts = [], ss = [];
    for (let i = 0; i < s.length;) { const t = s[i].t; let d = 0, c = 0; while (i < s.length && s[i].t === t) { d += s[i].d; c++; i++; } if (d) { S *= 1 - d / n; ts.push(t); ss.push(S); } n -= c; }
    return t => { let lo = 0, hi = ts.length; while (lo < hi) { const m = (lo + hi) >> 1; if (ts[m] <= t) lo = m + 1; else hi = m; } return lo ? ss[lo - 1] : 1; };
  }
  const cond = (S, a, b) => { const s = S(a); return s > 0.004 ? Math.max(0, (s - S(b)) / s) : 0; };

  // rows: {c: клієнт, t: мс дати, p: товар, q: кількість, s: сума, name, phone}
  const quant = (a, q) => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(q * s.length))]; };
  const DEF = { merge: 4, H: 30, late: 1.25, lost: 3, w: 1, trend: 0 };

  function clients(rows, now, cfg = DEF) {
    const by = new Map();
    for (const r of rows) { if (r.t > now) continue; let c = by.get(r.c); if (!c) by.set(r.c, c = { id: r.c, name: '', phone: '', rows: [] }); c.rows.push(r); if (r.name) c.name = r.name; if (r.phone) c.phone = r.phone; if (r.ok != null) c.ok = r.ok; }
    const out = [];
    for (const c of by.values()) {
      c.rows.sort((a, b) => a.t - b.t); c.orders = [];
      // кілька документів поспіль — це одна покупка
      for (const r of c.rows) { let o = c.orders[c.orders.length - 1]; if (!o || r.t - o.t > cfg.merge * DAY) c.orders.push(o = { t: r.t, s: 0, items: new Map() }); o.s += r.s || 0; if (r.p) { const it = o.items.get(r.p) || { q: 0, s: 0 }; it.q += r.q || 1; it.s += r.s || 0; o.items.set(r.p, it); } }
      delete c.rows; const n = c.orders.length;
      for (const o of c.orders) o.main = [...o.items].sort((a, b) => b[1].s - a[1].s || b[1].q - a[1].q)[0]?.[0] || '';
      c.gaps = c.orders.slice(1).map((o, i) => (o.t - c.orders[i].t) / DAY);
      c.last = c.orders[n - 1]; c.total = c.orders.reduce((a, o) => a + o.s, 0); c.avg = c.total / n; c.main = c.last.main; c.n = n;
      // чек просів: дві останні покупки проти звичних
      if (n >= 5) { const old = c.orders.slice(0, -2).slice(-8).reduce((a, o, _, x) => a + o.s / x.length, 0), nw = (c.orders[n - 1].s + c.orders[n - 2].s) / 2; c.drop = old > 0 && nw < old * .6 ? old - nw : 0; c.old = old; c.nw = nw; } else c.drop = 0;
      out.push(c);
    }
    return out;
  }

  function train(cl, now, cfg = DEF) {
    const all = cl.flatMap(c => c.gaps), prior = median(all) || 60, first = [], rep = [], prod = new Map(), us = [];
    const pace = g => { const m = median(g), v = cfg.trend && g.length > 2 ? (m + median(g.slice(-3))) / 2 : m; return Math.max(.5, (v * g.length + prior * cfg.w) / (g.length + cfg.w)); };
    for (const c of cl) c.orders.forEach((o, i) => {
      const nx = c.orders[i + 1], t = ((nx ? nx.t : now) - o.t) / DAY, ob = { t, d: nx ? 1 : 0 };
      if (i === 0) first.push(ob); else { const u = t / pace(c.gaps.slice(0, i)); rep.push({ t: u, d: ob.d }); if (nx) us.push(u); }
      if (o.main) { if (!prod.has(o.main)) prod.set(o.main, []); prod.get(o.main).push(ob); }
    });
    const items = new Map();
    for (const [p, ob] of prod) { const g = ob.filter(x => x.d).map(x => x.t); items.set(p, { n: ob.length, back: g.length, med: median(g) }); }
    { const z = new Map(); for (const c of cl) for (const o of c.orders) for (const [p, i] of o.items) { const x = z.get(p) || [0, 0]; x[0] += i.s; x[1]++; z.set(p, x); } for (const [p, x] of z) { const i = items.get(p); if (i) i.avg = x[0] / x[1]; else items.set(p, { n: 0, back: 0, med: 0, avg: x[0] / x[1] }); } }
    return { prior, pace, us, first: km(first), rep: km(rep.length > 20 ? rep : first.map(x => ({ t: x.t / prior, d: x.d }))), items, firstObs: first };
  }

  function score(cl, m, now, cfg = DEF) {
    const H = cfg.H;
    for (const c of cl) {
      const e = (now - c.last.t) / DAY; c.e = e;
      if (c.gaps.length) { c.pace = m.pace(c.gaps); c.p = cond(m.rep, e / c.pace, (e + H) / c.pace); }
      else { const it = m.items.get(c.main); c.pace = it && it.back >= 12 ? it.med : m.prior; c.p = cond(m.first, e, e + H); }
      const u = e / c.pace; c.u = u; c.due = c.last.t + c.pace * DAY; c.ev = c.p * (c.avg || 1);
      c.st = u < .75 ? 'early' : u < cfg.late ? 'now' : u < cfg.lost ? 'late' : 'lost';
    }
    return cl;
  }

  // Правила під конкретний бізнес: виводимо з ритму самих даних. user — те, що людина задала руками
  function tune(rows, now, user = {}) {
    // на великих базах правила підбираємо на частині клієнтів, рахуємо потім усіх
    const ids = new Set(rows.map(r => r.c)); if (ids.size > 5000) { const keep = new Set([...ids].filter((_, i) => i % Math.ceil(ids.size / 4000) === 0)); rows = rows.filter(r => keep.has(r.c)); }
    let med = median(clients(rows, now, { ...DEF, merge: .5 }).flatMap(c => c.gaps)) || 45;
    const cfg = { ...DEF, merge: med < 14 ? .5 : 4 };
    if (user.merge != null) cfg.merge = user.merge;
    const cl = clients(rows, now, cfg); med = median(cl.flatMap(c => c.gaps)) || 45;
    cfg.H = [7, 14, 30, 60, 90, 180].reduce((a, h) => Math.abs(Math.log(h / (med * .5))) < Math.abs(Math.log(a / (med * .5))) ? h : a, 30);
    if (user.H) cfg.H = user.H;
    // варіанти обираємо на старших місяцях, а звітуємо на новіших — інакше сама себе хвалила б
    let from = 6; const probe = backtest(rows, now, cfg, 6, 0);
    if (probe && probe.res.length >= 4) { from = Math.ceil(probe.res.length / 2); let best = -1; for (const v of [{ w: 1, trend: 0 }, { w: 1, trend: 1 }, { w: 3, trend: 0 }, { w: 3, trend: 1 }]) { const b = backtest(rows, now, { ...cfg, ...v }, 6, from); if (b && b.hit > best) { best = b.hit; Object.assign(cfg, v); } } }
    const m = train(cl, now, cfg), cl2 = (x, a, b) => Math.min(b, Math.max(a, x));
    if (m.us.length > 40) { cfg.late = +cl2(quant(m.us, .7), 1.15, 1.6).toFixed(2); cfg.lost = +cl2(quant(m.us, .95), 2, 4).toFixed(2); }
    if (user.late) cfg.late = user.late; if (user.lost) cfg.lost = Math.max(user.lost, cfg.late + .2);
    return { cfg, med, bt: backtest(rows, now, cfg, from, 0) };
  }

  // Чесна перевірка: стаємо в минуле, називаємо людей, дивимось, хто справді повернувся.
  // Беремо відрізки з from-го по (to+1)-й від кінця
  function backtest(rows, end, cfg = DEF, from = 6, to = 0, share = .1) {
    const res = [], H = cfg.H; let start = Infinity; for (const r of rows) if (r.t < start) start = r.t;
    for (let f = from; f > to; f--) {
      const cut = end - f * H * DAY; if (cut - start < Math.max(45, 3 * H) * DAY) continue;
      const cl = clients(rows, cut, cfg); if (cl.length < 40) continue; score(cl, train(cl, cut, cfg), cut, cfg);
      const b = new Set(); for (const r of rows) if (r.t > cut && r.t <= cut + H * DAY) b.add(r.c);
      const N = Math.max(10, Math.round(cl.length * share)), top = [...cl].sort((a, b) => b.p - a.p).slice(0, N), hit = a => a.reduce((s, c) => s + b.has(c.id), 0);
      res.push({ cut, all: cl.length, back: hit(cl), N, hit: hit(top), exp: top.reduce((a, c) => a + c.p, 0) });
    }
    const sum = k => res.reduce((a, r) => a + r[k], 0);
    return res.length ? { res, N: sum('N'), hit: sum('hit'), exp: sum('exp'), all: sum('all'), back: sum('back'), base: sum('back') / sum('all') } : null;
  }

  // П'ять показників, однакових для будь-якого бізнесу
  function health(cl, m, now, cfg) {
    const ripe = cl.filter(c => (now - c.orders[0].t) / DAY > m.prior * cfg.late), second = ripe.length ? ripe.filter(c => c.n > 1).length / ripe.length : 0;
    const tot = cl.reduce((a, c) => a + c.total, 0), reg = cl.filter(c => c.n > 1).reduce((a, c) => a + c.total, 0), k = Math.max(1, Math.round(cl.length * .1)), top = [...cl].sort((a, b) => b.total - a.total).slice(0, k).reduce((a, c) => a + c.total, 0);
    const late = cl.filter(c => c.n > 1 && (c.st === 'late' || c.st === 'lost')), one = cl.filter(c => c.n === 1 && c.u >= .75 && c.u < cfg.lost), dr = cl.filter(c => c.drop && c.st !== 'lost'), s = (a, f) => a.reduce((x, c) => x + f(c), 0);
    return { second, ripe: ripe.length, pace: m.prior, reg: tot ? reg / tot : 0, top: tot ? top / tot : 0, topN: k, money: tot > 0, late: { n: late.length, s: s(late, c => c.avg) }, one: { n: one.length, s: s(one, c => c.avg) }, drop: { n: dr.length, s: s(dr, c => c.drop) } };
  }
  // Приводи написати. leads — ті, з ким не домовились. Кожному клієнту — один найсильніший привід
  function reasons(cl, leads, m, now, cfg, w, term) {
    const out = [], D = DAY, seq = new Map(), firsts = cl.filter(c => c.n > 1);
    // що беруть після чого
    for (const c of firsts) for (let i = 0; i + 1 < c.orders.length; i++) { const a = c.orders[i].main; for (const b of c.orders[i + 1].items.keys()) if (a && b && a !== b) { if (!seq.has(a)) seq.set(a, new Map()); const x = seq.get(a); x.set(b, (x.get(b) || 0) + 1); } }
    const follow = a => { const x = seq.get(a); if (!x) return null; const [b, n] = [...x].sort((p, q) => q[1] - p[1])[0]; return n >= 4 ? b : null; };
    // як часто річниця справді повторюється в цих даних
    let ye = 0, yh = 0; for (const c of cl) for (const o of c.orders) if (now - o.t > 400 * D) { ye++; if (c.orders.some(z => z.t - o.t > 335 * D && z.t - o.t < 395 * D)) yh++; }
    const yp = ye >= 30 ? yh / ye : null;
    for (const c of cl) {
      const e = c.e, a = c.avg || 0, add = (k, base, p, x) => { if (w[k]) cand.push({ c, k, base, p, r: w[k] * (p == null ? .12 : p) * (base || 1), ...x }); }, cand = [];
      if (c.n > 1 && (c.st === 'now' || c.st === 'late')) add('cyc', a, c.p, {});
      if (c.n > 1 && c.st === 'lost' && c.u < 12) add('lost', a, c.p, {});
      if (c.drop && c.st !== 'lost') add('drop', c.drop, .2, {});
      if (term) { const left = term - e; if (left > -45 && left < 21) add('term', a, null, { left: Math.round(left) }); }
      if (e > 60) { const o = c.orders.find(o => { const d = (now - o.t) / D; return d > 344 && d < 362; }); if (o) add('year', o.s, yp, { o }); }
      if (e > 6 && e < 120) { const b = follow(c.main); if (b && !c.orders.some(o => o.items.has(b))) add('next', m.items.get(b)?.avg || a, .1, { b }); }
      if (e >= 3 && e <= 14) add('care', 0, null, { r0: a * .05 });
      if (c.n === 1 && e > 45 && e < 400) add('refer', 0, null, { r0: a * .03 });
      for (const x of cand) if (x.r0 != null) x.r = x.r0 * w[x.k];
      cand.sort((p, q) => q.r - p.r); if (cand[0]) out.push(cand[0]);
    }
    const have = new Set(cl.filter(c => c.e < 60).map(c => c.id));
    for (const l of leads) { const e = (now - l.t) / D; if (e >= 1 && e < 90 && !have.has(l.c) && w.lead) out.push({ c: { id: l.c, name: l.name, phone: l.phone, main: l.p, avg: l.s, n: 0, e, last: { t: l.t }, ok: l.ok }, k: 'lead', base: l.s, p: null, r: w.lead * .2 * (l.s || 1) * (e < 30 ? 1 : .5) }); }
    // черга: цінні першими, але без десятка однакових приводів поспіль; кожен п'ятий — відгук чи рекомендація
    const pool = {}; for (const x of out.sort((a, b) => b.r - a.r)) (pool[x.k] = pool[x.k] || []).push(x);
    const used = {}, res = [], soc = ['care', 'refer'], every = (w.care || 0) >= 1 ? 3 : 5; const pickBest = ks => { let b = null; for (const k of ks) if (pool[k]?.length) { const s = pool[k][0].r / (1 + (used[k] || 0) * .7); if (!b || s > b[0]) b = [s, k]; } if (!b) return false; used[b[1]] = (used[b[1]] || 0) + 1; res.push(pool[b[1]].shift()); return true; };
    const main = Object.keys(pool).filter(k => !soc.includes(k)); for (let i = 1; res.length < out.length; i++) { if (i % every === 0 ? !(pickBest(soc) || pickBest(main)) : !(pickBest(main) || pickBest(soc))) break; }
    return res;
  }
  root.Povtor = { DAY, median, km, clients, train, score, tune, backtest, health, reasons, DEF };
})(typeof module !== 'undefined' ? module.exports : window);
