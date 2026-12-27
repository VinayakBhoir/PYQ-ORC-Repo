
(() => {
  const input = document.querySelector('input[name="file_scan"]');
  if (!input) return;

  const slot = input.closest(".slot");
  const box = document.createElement("div");

  box.innerHTML = `
    <select>
      <option value="en">English</option>
      <option value="mr">Marathi</option>
      <option value="hi">Hindi</option>
    </select>

    AI:
    <select class="ai">
      <option value="">Off</option>
      <option value="local">Local</option>
      <option value="online">Online</option>
    </select>

    <button type="button">Read text</button>
    <span></span>

    <details>
      <summary>Raw OCR text</summary>
      <pre style="white-space:pre-wrap"></pre>
    </details>
  `;

  slot.appendChild(box);

  const [select, toggle, button, status, raw] =
    ["select", ".ai", "button", "span", "pre"]
      .map(s => box.querySelector(s));

  const field = name =>
    document.querySelector(`[name="${name}"]`);

  // Remember AI selection
  try {
    toggle.value = localStorage.getItem("aiChoice") || "";
  } catch {}

  toggle.onchange = () => {
    try {
      localStorage.setItem("aiChoice", toggle.value);
    } catch {}
  };

  button.onclick = async () => {
    let image = input.files[0];

    const saved = slot.querySelector("img");

    if (!image && saved) {
      image = await (await fetch(saved.src)).blob();
    }

    if (!image) {
      status.textContent = "Add a scan image first.";
      return;
    }

    const lang = select.value;
    const body = new FormData();

    body.append("image", image, "scan.png");
    body.append("lang", lang);

    if (toggle.value) {
      body.append("use_ai", toggle.value);
    }

    status.textContent = toggle.value
      ? "Reading with AI, please wait..."
      : "Reading...";

    button.disabled = true;

    try {
      const response = await fetch("/ocr", {
        method: "POST",
        body
      });

      const data = await response.json();

      if (!response.ok) {
        status.textContent = data.detail || "OCR failed.";
        return;
      }

      raw.textContent = data.raw || "";

      status.textContent =
        data.warning || "Done. Please proofread.";

      fill(lang, data);

    } catch (error) {
      console.error("OCR error:", error);
      status.textContent =
        "Reading failed. Check the terminal.";

    } finally {
      button.disabled = false;
    }
  };

  function fill(lang, data) {
    const stem = field(`${lang}_stem`);

    if (
      stem.value &&
      !confirm("Replace the text already in this language?")
    ) {
      return;
    }

    stem.closest("details").open = true;
    stem.value = data.stem || "";

    const format = field("format");

    if (data.format) {
      format.value = data.format;
    } else if (
      data.statements &&
      format.value !== "match"
    ) {
      format.value = "statements";
    }

    format.dispatchEvent(new Event("change"));

    for (const name of [
      "statements",
      "list1",
      "list2",
      "list2_title",
      "closing"
    ]) {
      field(`${lang}_${name}`).value = data[name] || "";
    }

    // Keep match-list lines with the question
    // when using plain OCR.
    if (!data.format && format.value === "match" && data.statements) {
      stem.value += "\n" + data.statements;
    }

    // Fill answer options
    for (let i = 1; i <= 5; i++) {
      field(`${lang}_opt${i}`).value =
        data.options?.[i - 1] || "";
    }

    // Suggestions never overwrite existing values
    for (const name of ["topic", "tags"]) {
      const target = field(name);

      if (data[name] && !target.value) {
        target.value = data[name];
      }
    }
  }
})();
