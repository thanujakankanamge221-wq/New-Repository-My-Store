/* Wallet page extras: convert wallet -> Sakindu Coins, buy / redeem Sakindu Gift Cards. Logic lives in db.js. */
const wx$ = id => document.getElementById(id);
function wxMsg(id, text, cls){ const e = wx$(id); if(!e) return; e.innerHTML = text; e.className = 'verify-status' + (cls ? ' ' + cls : ''); }
function wxSession(msgId){
  const s = getSession();
  if(!s){ wxMsg(msgId, '⚠️ මුලින් Login / Sign Up වෙන්න ඕන.'); try{ openAuth('login'); }catch(e){} return null; }
  return s;
}
function wxSetAmt(id, v){
  const s = getSession();
  wx$(id).value = v === 'all' ? Math.floor(s ? getWalletBalance(s.phone, 'ez') : 0) : v;
}
function wxPaint(){
  const s = getSession(); if(!s || !wx$('wxWal')) return;
  wx$('wxWal').textContent = fmtRs2(getWalletBalance(s.phone, 'ez'));
  wx$('wxCoin').textContent = Math.floor(getWalletBalance(s.phone, 'coins')).toLocaleString('en-US');
}
function wxSync(r){
  const s = getSession(); if(!s) return;
  if(r.balance != null) setCachedBalance(s.phone, 'ez', r.balance);
  if(r.coinBalance != null) setCachedBalance(s.phone, 'coins', r.coinBalance);
  try{ renderWallet(); }catch(e){}
  wxPaint();
}
/* each tool opens on its own, like the eZ Cash / Bank / Redeem Code cards */
const WX_TITLES = { ref: '🤝 Ref Code Redeem', giftbuy: '🎁 Buy Gift Card', giftredeem: '🎟️ Redeem Gift Card', coins: '🪙 Convert to Coins' };
function openWx(p){
  document.getElementById('wlMethods').style.display = 'none'; document.getElementById('wlWx').style.display = 'block';
  document.querySelectorAll('.wx-panel').forEach(e => { e.style.display = e.dataset.p === p ? 'block' : 'none'; });
  document.getElementById('wxBadge').textContent = WX_TITLES[p] || 'Wallet';
  document.getElementById('wxListCard').style.display = (p === 'giftbuy' || p === 'giftredeem') ? 'block' : 'none';
  wxPaint(); if(p === 'giftbuy' || p === 'giftredeem') wxLoadGifts();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}
function closeWx(){ document.getElementById('wlWx').style.display = 'none'; document.getElementById('wlMethods').style.display = 'block'; }
function wxErr(e){
  if(e.code === 'daily') return '⏳ ' + escHtml(e.message);
  if(e.code === 'insufficient') return '❌ Wallet balance එක මදි.';
  if(e.code === 'invalid') return '❌ ' + escHtml(e.message);
  if(e.code === 'used') return '⚠️ මේ Gift Card එක කලින් redeem කරලා' + (e.by ? ' (' + escHtml(e.by) + ' විසින්)' : '') + '.';
  return '❌ ' + escHtml(e.message || e);
}
async function wxConvertCoins(){
  const s = wxSession('wxCoinMsg'); if(!s) return;
  const amt = Math.floor(Number(wx$('wxCoinAmt').value));
  if(!(amt >= 1)){ wxMsg('wxCoinMsg', '⚠️ Convert කරන්න ඕන ගාන දාන්න.', 'err'); return; }
  if(!confirm(`Wallet එකෙන් Rs. ${amt} ක් කපලා Sakindu Coins ${amt} ක් ගන්නද?`)) return;
  const b = wx$('wxCoinBtn'); b.disabled = true; wxMsg('wxCoinMsg', '⏳ Converting...');
  try{
    const r = await fsConvertToCoins(s.phone, amt);
    wxSync(r); wx$('wxCoinAmt').value = '';
    wxMsg('wxCoinMsg', `✅ 🪙 ${r.coins.toLocaleString('en-US')} Coins add උනා! Wallet: ${fmtRs2(r.balance)}`, 'ok');
  }catch(e){ wxMsg('wxCoinMsg', wxErr(e), 'err'); }
  b.disabled = false;
}
async function wxBuyGift(){
  const s = wxSession('wxGiftMsg'); if(!s) return;
  const amt = Math.floor(Number(wx$('wxGiftAmt').value));
  if(!(amt >= GIFT_MIN && amt <= GIFT_MAX)){ wxMsg('wxGiftMsg', `⚠️ Gift Card ගාන Rs. ${GIFT_MIN} – ${GIFT_MAX} අතර දාන්න.`, 'err'); return; }
  if(!confirm(`Wallet එකෙන් Rs. ${amt} ක් කපලා Rs. ${amt} Gift Card එකක් ගන්නද?`)) return;
  const b = wx$('wxGiftBtn'); b.disabled = true; wxMsg('wxGiftMsg', '⏳ Generating...'); wx$('wxGiftResult').style.display = 'none';
  try{
    const note = (wx$('wxGiftNote').value || '').trim();
    const r = await fsBuyGiftCard(s.phone, s.name || '', amt, note);
    wxSync(r); wx$('wxGiftAmt').value = ''; wx$('wxGiftNote').value = ''; wx$('wxNoteCnt').textContent = '0';
    wxMsg('wxGiftMsg', `✅ Gift Card එක හැදුණා! Wallet: ${fmtRs2(r.balance)}`, 'ok');
    const box = wx$('wxGiftResult');
    box.innerHTML = `<div class="wx-gc"><div class="wx-gc-top"><span>🎁 SAKINDU GIFT CARD</span><b>Rs. ${r.amount.toLocaleString('en-US')}</b></div>
      <div class="wx-gc-code" id="wxNewCode">${escHtml(r.code)}</div><div class="wx-gc-from">From: ${escHtml(s.name || 'Sakindu Store user')}</div>${r.note ? `<div class="wx-gc-note">“${escHtml(r.note)}”</div>` : ''}
      <div class="wx-gc-btns"><button type="button" onclick="wxCopy('${r.code}',this)">📋 Copy</button><a target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent('🎁 ' + (s.name || 'මම') + ' ඔබට Sakindu Store Gift Card එකක් එවනවා (Rs. ' + r.amount + ')!' + (r.note ? '\n“' + r.note + '”' : '') + '\nCode: ' + r.code + '\nRedeem: Wallet → Redeem Gift Card')}">💬 WhatsApp</a></div></div>`;
    box.style.display = 'block'; wxLoadGifts();
  }catch(e){ wxMsg('wxGiftMsg', wxErr(e), 'err'); }
  b.disabled = false;
}
function wxCopy(text, btn){
  try{ navigator.clipboard.writeText(text); }catch(e){ const t = document.createElement('textarea'); t.value = text; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); }
  if(btn){ const o = btn.textContent; btn.textContent = '✅ Copied'; setTimeout(() => btn.textContent = o, 1400); }
}
async function wxRedeemGift(){
  const s = wxSession('wxRedeemMsg'); if(!s) return;
  const code = wx$('wxGiftCode').value; if(!code.trim()){ wxMsg('wxRedeemMsg', '⚠️ Gift Card code එක ඇතුළත් කරන්න.', 'err'); return; }
  const b = wx$('wxRedeemBtn'); b.disabled = true; wxMsg('wxRedeemMsg', '⏳ Checking...');
  try{
    const r = await fsRedeemGiftCard(code, s.phone, s.name || '');
    wxSync(r); wx$('wxGiftCode').value = '';
    wxMsg('wxRedeemMsg', `🎉 Rs. ${r.amount.toLocaleString('en-US')} Wallet එකට add උනා!<br>🎁 Gift from <b>${escHtml(r.fromName)}</b>${r.note ? `<br><i>“${escHtml(r.note)}”</i>` : ''}`, 'ok');
    wxLoadGifts();
  }catch(e){ wxMsg('wxRedeemMsg', wxErr(e), 'err'); }
  b.disabled = false;
}
async function wxLoadGifts(){
  const s = getSession(), el = wx$('wxGiftList'); if(!el) return;
  if(!s){ el.innerHTML = '<div class="wx-empty">Login වෙන්න.</div>'; return; }
  try{
    const { sent, got } = await fsGetMyGiftCards(s.phone);
    const dt = ms => ms ? new Date(ms).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '';
    const sentH = sent.map(g => `<div class="wx-row"><div><b>Rs. ${g.amount.toLocaleString('en-US')}</b><small>${dt(g.createdMs)}</small><code>${escHtml(g.code)}</code>${g.note ? `<small>“${escHtml(g.note)}”</small>` : ''}</div>
      <div class="wx-st ${g.status === 'active' ? 'on' : 'done'}">${g.status === 'active' ? '🟢 Unused' : '✅ Redeemed by<br><b>' + escHtml(g.redeemedByName || 'user') + '</b><small>' + dt(g.redeemedMs) + '</small>'}</div>
      ${g.status === 'active' ? `<button type="button" class="wx-mini" onclick="wxCopy('${g.code}',this)">📋</button>` : ''}</div>`).join('');
    const gotH = got.map(g => `<div class="wx-row"><div><b>+ Rs. ${g.amount.toLocaleString('en-US')}</b><small>${dt(g.redeemedMs)}</small>${g.note ? `<small>“${escHtml(g.note)}”</small>` : ''}</div><div class="wx-st done">🎁 From<br><b>${escHtml(g.buyerName || 'user')}</b></div></div>`).join('');
    el.innerHTML = (sentH ? '<div class="wx-h">🛍️ ඔබ ගත්ත Gift Cards</div>' + sentH : '') + (gotH ? '<div class="wx-h">🎁 ඔබට ලැබුණු Gift Cards</div>' + gotH : '') || '<div class="wx-empty">තවම Gift Cards නැහැ.</div>';
  }catch(e){ el.innerHTML = '<div class="wx-empty">Load කරන්න බැරි උනා: ' + escHtml(e.message || e) + '</div>'; }
}
window.addEventListener('DOMContentLoaded', () => {
  const HASH = { '#refcode': 'ref', '#coins': 'coins', '#giftcard': 'giftbuy', '#giftredeem': 'giftredeem' };
  if(HASH[location.hash]) openWx(HASH[location.hash]);
  let last = null;
  const tick = () => { const s = getSession(), p = s ? s.phone : null; if(p !== last){ last = p; wxPaint(); wxLoadGifts(); } else wxPaint(); };
  setTimeout(tick, 600); setInterval(tick, 2500);
});
