(() => {
  const input = document.querySelector('input[name="file_scan"]');
  if (!input) return;
  const slot = input.closest(".slot");
  const box = document.createElement("div");
  box.innerHTML = `
    <select><option value="en">English</option><option value="mr">Marathi</option>
      <option value="hi">Hindi</option></select>
    <button type="button">Read text</button> <span></span>
    <details><summary>Raw OCR text</summary><pre style="white-space:pre-wrap"></pre></details>`;
  slot.appendChild(box);
  const [select, button, status, raw] =
    ["select", "button", "span", "pre"].map(s => box.querySelector(s));
  const field = name => document.querySelector(`[name="${name}"]`);

  button.onclick = async () => {
    let image = input.files[0];
    const saved = slot.querySelector("img");
    if (!image && saved) image = await (await fetch(saved.src)).blob();
    if (!image) { status.textContent = "Add a scan image first."; return; }

    const lang = select.value;
    const body = new FormData();
    body.append("image", image, "scan.png");
    body.append("lang", lang);
    status.textContent = "Reading...";
    const response = await fetch("/ocr", { method: "POST", body });
    const data = await response.json();
    if (!response.ok) { status.textContent = data.detail; return; }
    raw.textContent = data.raw;
    status.textContent = "Done. Please proofread.";

    const stem = field(`${lang}_stem`);
    if (stem.value && !confirm("Replace the text already in this language?")) return;
    stem.closest("details").open = true;
    stem.value = data.stem;
    if (data.statements) {
      const format = field("format");
      if (format.value !== "match") format.value = "statements";
      format.dispatchEvent(new Event("change"));
      if (format.value === "statements") {
        field(`${lang}_statements`).value = data.statements;
      } else {
        stem.value += "\n" + data.statements;
      }
      field(`${lang}_closing`).value = data.closing;
    }
    data.options.forEach((text, i) => { field(`${lang}_opt${i + 1}`).value = text; });
  };
})();