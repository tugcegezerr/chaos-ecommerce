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
