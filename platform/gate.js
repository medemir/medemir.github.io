// Decrypts platform.bin with a key made from the pincode. The content is not in this repository in readable form.
{
const $ = s => document.querySelector(s), KEEP = 'platform-key', N = 1000000;
const store = v => { try { if (v === undefined) return sessionStorage.getItem(KEEP); v === null ? sessionStorage.removeItem(KEEP) : sessionStorage.setItem(KEEP, v) } catch { return null } };
const b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))), un = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
let data; const file = () => data ||= fetch('platform.bin').then(r => { if (!r.ok) throw new Error('net'); return r.arrayBuffer() }).then(b => new Uint8Array(b)).catch(e => { data = null; throw new Error('net') });
const derive = async (pin, salt) => crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', iterations: N, salt }, await crypto.subtle.importKey('raw', new TextEncoder().encode(pin), 'PBKDF2', false, ['deriveBits']), 256);
const open = async bits => {
  const d = await file(), key = await crypto.subtle.importKey('raw', bits, 'AES-GCM', false, ['decrypt']);
  const zip = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: d.slice(16, 28) }, key, d.slice(28));
  const { css, body, js } = JSON.parse(await new Response(new Blob([zip]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
  store(b64(bits)); $('#gate-css').remove(); document.title = 'Vloeiend aan het werk';
  const st = document.createElement('style'); st.textContent = css; document.head.append(st); document.body.innerHTML = body;
  const sc = document.createElement('script'); sc.textContent = js; document.body.append(sc);
  $('#lockout').addEventListener('click', () => { store(null); location.hash = ''; location.reload() });
};
$('#gate').addEventListener('submit', async e => { e.preventDefault(); const b = $('#gate button'), m = $('#msg'); b.disabled = true; m.textContent = 'Even geduld…';
  try { const d = await file(); await open(await derive($('#pin').value.trim(), d.slice(0, 16))) }
  catch (x) { if (!$('#gate')) throw x; m.textContent = x.message === 'net' ? 'Laden is niet gelukt. Controleer je internet.' : 'Deze pincode klopt niet.'; b.disabled = false; $('#pin').select() } });
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => { });
const kept = store(); if (kept) open(un(kept)).catch(() => $('#gate') && store(null));
}
