(() => {
  const input = document.querySelector('input[name="file_scan"]');
  if (!input) return;
  const slot = input.closest(".slot");
  const box = document.createElement("div");
  box.innerHTML = `
    <select><option value="en">English</option><option value="mr">Marathi</option>
      <option value="hi">Hindi</option></select>
    <input type="checkbox" class="ai"> AI mode
    <button type="button">Read text</button> <span></span>
    <details><summary>Raw OCR text</summary><pre style="white-space:pre-wrap"></pre></details>`;
  slot.appendChild(box);
  const [select, toggle, button, status, raw] =
    ["select", ".ai", "button", "span", "pre"].map(s => box.querySelector(s));
  const field = name => document.querySelector(`[name="${name}"]`);

  try { toggle.checked = localStorage.getItem("aiMode") === "1"; } catch {}
  toggle.onchange = () => {
    try { localStorage.setItem("aiMode", toggle.checked ? "1" : "0"); } catch {}
  };

  button.onclick = async () => {
    let image = input.files[0];
    const saved = slot.querySelector("img");
    if (!image && saved) image = await (await fetch(saved.src)).blob();
    if (!image) { status.textContent = "Add a scan image first."; return; }

    const lang = select.value;
    const body = new FormData();
    body.append("image", image, "scan.png");
    body.append("lang", lang);
    if (toggle.checked) body.append("use_ai", "1");
    status.textContent = toggle.checked ? "Reading with AI, please wait..." : "Reading...";
    button.disabled = true;
    try {
      const response = await fetch("/ocr", { method: "POST", body });
      const data = await response.json();
      if (!response.ok) { status.textContent = data.detail; return; }
      raw.textContent = data.raw;
      status.textContent = data.warning || "Done. Please proofread.";
      fill(lang, data);
    } catch {
      status.textContent = "Reading failed. Check the terminal.";
    } finally {
      button.disabled = false;
    }
  };

  function fill(lang, data) {
    const stem = field(`${lang}_stem`);
    if (stem.value && !confirm("Replace the text already in this language?")) return;
    stem.closest("details").open = true;
    stem.value = data.stem;

    const format = field("format");
    if (data.format) format.value = data.format;
    else if (data.statements && format.value !== "match") format.value = "statements";
    format.dispatchEvent(new Event("change"));

    for (const name of ["statements", "list1", "list2", "list2_title", "closing"]) {
      field(`${lang}_${name}`).value = data[name] || "";
    }
    // Plain OCR can't split match lists, so keep those lines with the question
    if (!data.format && format.value === "match" && data.statements) {
      stem.value += "\n" + data.statements;
    }
    for (let i = 1; i <= 5; i++) {
      field(`${lang}_opt${i}`).value = data.options[i - 1] || "";
    }
    // Suggestions never overwrite what you typed
    for (const name of ["topic", "tags"]) {
      if (data[name] && !field(name).value) field(name).value = data[name];
    }
  }
})();