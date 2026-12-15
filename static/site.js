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
