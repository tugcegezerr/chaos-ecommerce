// Browser side of vault.py and the chaos-encryption source: same steps, same bytes.
// The password and the data key stay here. The server only ever receives the proof.
globalThis.vault = (() => {
  const ITERATIONS = 600000; // must equal ITERATIONS in vault.py
  const utf8 = new TextEncoder();
  const hash = async data => new Uint8Array(await crypto.subtle.digest("SHA-256", data));

  async function derive(key, label) {
    const mac = await crypto.subtle.importKey("raw", key, {name: "HMAC", hash: "SHA-256"}, false, ["sign"]);
    return new Uint8Array(await crypto.subtle.sign("HMAC", mac, typeof label === "string" ? utf8.encode(label) : label));
  }

  async function credentials(password, salt) {
    const base = await crypto.subtle.importKey("raw", utf8.encode(password), "PBKDF2", false, ["deriveBits"]);
    const root = new Uint8Array(await crypto.subtle.deriveBits(
      {name: "PBKDF2", hash: "SHA-256", salt, iterations: ITERATIONS}, base, 256));
    return {key: await derive(root, "data-v2"), proof: hex(await derive(root, "login-v2"))};
  }

  // Three 53-bit fractions in [0, 1) from the first 24 bytes of a digest.
  function fractions(digest) {
    const view = new DataView(digest.buffer, digest.byteOffset);
    return [0, 8, 16].map(i => Number(view.getBigUint64(i) >> 11n) / 2 ** 53);
  }

  const A = 0.6, B = 8, C = 0.5, D = 0.5, H = 0.01, TRANSIENT = 2000;

  async function initialState(key, nonce) {
    const base = fractions(await derive(key, "trajectory-v1")).map(f => 0.1 + 0.1 * f);
    const packed = new Uint8Array(68 + nonce.length);
    const view = new DataView(packed.buffer);
    [...base, A, B, C, D, H].forEach((v, i) => view.setFloat64(8 * i, v));
    view.setUint32(64, TRANSIENT);
    packed.set(nonce, 68);
    const shift = fractions(await hash(packed));
    return base.map((v, i) => v + 0.1 * shift[i]);
  }

  // The order of every floating point operation matters: it must match system.py exactly.
  const slope = ([x, y, z]) => [y - z - A * x, B * x - C * y - x * z, x * x - D * z];
  const move = (s, h, k) => s.map((v, i) => v + h * k[i]);
  function rk4(s) {
    const k1 = slope(s), k2 = slope(move(s, 0.5 * H, k1));
    const k3 = slope(move(s, 0.5 * H, k2)), k4 = slope(move(s, H, k3));
    return s.map((v, i) => v + (H / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
  }

  function rank(values, scale) {
    const parts = values.map(v => (Math.abs(v) * scale) % 1);
    return parts.map((_, i) => i).sort((a, b) => parts[a] - parts[b] || a - b);
  }
  const quantize = values => values.map(v => Math.floor(Math.abs(v) * 1e12) % 256);

  function unchain(data, stream, inverse) {
    return data.map((c, i) => (inverse[c ^ stream[i]] - (i ? data[i - 1] : 0)) & 255);
  }

  async function decryptChaos(cipher, key, nonce) {
    const n = cipher.length, stream = [];
    let state = await initialState(key, nonce);
    for (let i = 0; i < TRANSIENT; i++) state = rk4(state);
    while (stream.length < n + 256) stream.push(...(state = rk4(state)));
    const order = rank(stream.slice(0, n), 1e3);
    const inverse = [];
    rank(stream.slice(n, n + 256), 1e6).forEach((v, i) => inverse[v] = i);
    const k1 = quantize(stream.slice(0, n)), k2 = quantize(stream.slice(256, n + 256));
    const forward = unchain(Array.from(cipher).reverse(), k2.reverse(), inverse).reverse();
    const mixed = unchain(forward, k1, inverse);
    const plain = new Uint8Array(n);
    order.forEach((place, i) => plain[place] = mixed[i]);
    return plain;
  }

  // Throws when the key, the packet or its order does not match.
  async function reveal(key, blob, context) {
    const outer = await crypto.subtle.importKey("raw", await derive(key, "outer"), "AES-GCM", false, ["decrypt"]);
    const data = new Uint8Array(await crypto.subtle.decrypt(
      {name: "AES-GCM", iv: blob.slice(0, 12), additionalData: utf8.encode(context)}, outer, blob.slice(12)));
    const plain = await decryptChaos(data.slice(48), key, data.slice(0, 16));
    if (hex(await derive(await derive(key, "check"), plain)) !== hex(data.slice(16, 48)))
      throw new Error("Numeric drift between Python and the browser");
    return plain;
  }

  const hex = data => Array.from(data, b => b.toString(16).padStart(2, "0")).join("");
  const unhex = text => Uint8Array.from(text.match(/../g) || [], b => parseInt(b, 16));
  return {credentials, reveal, hex, unhex};
})();
