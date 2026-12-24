const form = document.querySelector("#experiment");
if (form) {
  const fields = form.elements;
  function update() {
    fields.h.readOnly = fields.kind.value === "map";
    fields.h.closest("label").hidden = fields.h.readOnly;
  }
  fields.kind.onchange = update;
  update();
  for (const b of form.querySelectorAll("[data-example]")) b.onclick = () => {
    const r = b.dataset.example;
    const values = r === "reference" ?
      ["ode","x,y,z","x = y-z-a*x\ny = b*x-c*y-x*z\nz = x**2-d*z","a=0.6,b=8,c=0.5,d=0.5","x=0.1,y=0.1,z=0.1","all"] :
      ["map","x","x = r*x*(1-x)","r="+r,"x=0.2","x"];
    ["kind","variables","equations","params","initial","source"].forEach((k,i)=>fields[k].value=values[i]);
    fields.h.value="0.01"; fields.steps.value="10000"; fields.burn.value="2000";
    document.querySelectorAll(".issue,[role=alert]").forEach(node=>node.remove());
    form.querySelectorAll("[aria-invalid]").forEach(node=>node.setAttribute("aria-invalid","false"));
    update();
  };
  form.addEventListener("submit", () => {
    form.querySelector("[type=submit]").disabled = true;
    const start = Date.now();
    const show = () => form.querySelector("output").textContent =
      (fields.mode.value==="tools" ? "Analiz ve testler" : "Analiz")+" sürüyor · "+Math.floor((Date.now()-start)/1000)+" / 55 sn";
    show(); setInterval(show,1000);
  });
  form.querySelector('[aria-invalid="true"]')?.focus();
}

const reveal = document.querySelector("#reveal");
if (reveal) {
  const password = document.querySelector("#password");
  reveal.onclick = () => {
    const show = password.type === "password";
    password.type = show ? "text" : "password";
    reveal.setAttribute("aria-pressed", String(show));
    reveal.setAttribute("aria-label", show ? "Parolayı gizle" : "Parolayı göster");
  };
}

// Twisted elliptical orbits drawn once, without loading remote artwork.
const orbit = document.querySelector("#orbit");
if (orbit) {
  const ctx = orbit.getContext("2d");
  const color = ctx.createLinearGradient(130, 460, 1060, 120);
  color.addColorStop(0, "#af59ff");
  color.addColorStop(.5, "#676cff");
  color.addColorStop(1, "#46ffda");
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.6;
  ctx.globalAlpha = .65;
  for (let i=0; i<86; i++) {
    ctx.beginPath();
    for (let j=0; j<=300; j++) {
      const t = j*Math.PI/150, u = i/85;
      const x = 600 + (370+150*u)*Math.cos(t);
      const y = 300 - .14*(x-600) + (145-86*u)*Math.sin(2*t+u*2.2) + 58*Math.sin(t);
      ctx.lineTo(x,y);
    }
    ctx.closePath();
    ctx.stroke();
  }
}

const orders = document.querySelector(".orders");
if (orders) {
  const cards = Array.from(orders.children);
  const query = document.querySelector("#query");
  const status = document.querySelector("#status");
  const sort = document.querySelector("#sort");
  const empty = document.querySelector(".empty");
  const label = card => card.querySelector("mark").textContent;
  for (const value of new Set(cards.map(label))) {
    status.add(new Option(value, value));
  }

  function filter() {
    const term = query.value.trim().toLowerCase();
    let count = 0;
    for (const card of cards) {
      const fields = card.querySelector(".serial").textContent + " " + card.querySelector("time").textContent;
      card.hidden = !fields.toLowerCase().includes(term) || (status.value !== "" && label(card) !== status.value);
      if (!card.hidden) count++;
    }
    document.querySelector("#matches").textContent = count === cards.length
      ? count + " sipariş" : count + " / " + cards.length + " sipariş";
    empty.hidden = count !== 0;
  }
  query.oninput = status.onchange = filter;
  sort.onchange = () => orders.replaceChildren(...(sort.value === "old" ? [...cards].reverse() : cards));
  document.querySelector("#clear").onclick = () => {
    query.value = status.value = "";
    filter();
    query.focus();
  };
  document.querySelector(".tools").hidden = false;
  filter();
}

// End-to-end part: the key is derived from the password here and stays in this tab.
const KEY = "yorunge-key";
const problem = document.querySelector("#problem");
function fail(message) {
  problem.textContent = message;
  problem.hidden = false;
}

const login = document.querySelector("#login");
if (login) {
  sessionStorage.removeItem(KEY);
  login.addEventListener("submit", async event => {
    event.preventDefault();
    const button = login.querySelector(".primary");
    button.disabled = true;
    try {
      if (!globalThis.crypto?.subtle) throw new Error("Şifre çözme için HTTPS ya da 127.0.0.1 adresi gerekli.");
      const response = await fetch("/tuz", {method: "POST", body: new URLSearchParams({name: login.elements.name.value})});
      if (!response.ok) throw new Error("Sunucuya ulaşılamadı. Tekrar deneyin.");
      const {salt} = await response.json();
      const {key, proof} = await vault.credentials(document.querySelector("#password").value, vault.unhex(salt));
      sessionStorage.setItem(KEY, vault.hex(key));
      login.elements.proof.value = proof;
      login.submit();
    } catch (error) {
      fail(error.message);
      button.disabled = false;
    }
  });
}

document.querySelector(".account")?.addEventListener("submit", () => sessionStorage.removeItem(KEY));

const payment = document.querySelector("#payment");
if (payment) (async () => {
  const count = document.querySelector("#count");
  const key = sessionStorage.getItem(KEY);
  if (!key) {
    count.textContent = "Şifreli";
    return fail("Anahtar bu sekmede yok. Ödemeyi açmak için çıkış yapıp yeniden giriş yapın.");
  }
  try {
    const blob = Uint8Array.from(atob(payment.dataset.blob), c => c.charCodeAt(0));
    const lines = JSON.parse(new TextDecoder().decode(await vault.reveal(vault.unhex(key), blob, payment.dataset.context)));
    const methods = {credit_card: "Kredi kartı", debit_card: "Banka kartı", voucher: "Kupon", boleto: "Boleto", not_defined: "Belirsiz"};
    const cents = lines.reduce((sum, l) => sum + BigInt(l.brl.replace(".", "")), 0n).toString().padStart(3, "0");
    for (const l of lines) {
      const row = payment.querySelector("tbody").insertRow();
      for (const value of [l.seq, methods[l.method] ?? l.method, l.count, l.brl.replace(".", ",")])
        row.insertCell().textContent = value;
    }
    document.querySelector("#total").textContent = cents.slice(0, -2) + "," + cents.slice(-2) + " BRL";
    count.textContent = lines.length + " ödeme kaydı · tarayıcınızda çözüldü";
  } catch {
    count.textContent = "Şifreli";
    fail("Ödeme doğrulanamadı.");
  }
})();
