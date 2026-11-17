"use strict";
/* Seletor de cor do painel: área de saturação/brilho, barra de matiz e os campos #, RGB e HSL (nessa ordem).
   É próprio, em vez do seletor do sistema, para a ordem dos campos ser essa e para não tirar o foco da janela. */

const ColorMath = {
  hexToRgb(hex) {
    const value = parseInt(hex.replace("#", ""), 16);
    return [value >> 16, (value >> 8) & 255, value & 255];
  },
  rgbToHex(r, g, b) {
    return "#" + [r, g, b].map(channel => Math.round(channel).toString(16).padStart(2, "0")).join("");
  },
  /** h em graus (0–360); s e v de 0 a 1. */
  rgbToHsv(r, g, b) {
    const max = Math.max(r, g, b), min = Math.min(r, g, b), delta = max - min;
    let h = 0;
    if (delta) {
      if (max === r) h = ((g - b) / delta) % 6;
      else if (max === g) h = (b - r) / delta + 2;
      else h = (r - g) / delta + 4;
      h = (h * 60 + 360) % 360;
    }
    return [h, max ? delta / max : 0, max / 255];
  },
  hsvToRgb(h, s, v) {
    const f = n => {
      const k = (n + h / 60) % 6;
      return 255 * (v - v * s * Math.max(0, Math.min(k, 4 - k, 1)));
    };
    return [f(5), f(3), f(1)];
  },
  /** h em graus; s e l de 0 a 100, arredondados como aparecem nos campos. */
  rgbToHsl(r, g, b) {
    const max = Math.max(r, g, b) / 255, min = Math.min(r, g, b) / 255, l = (max + min) / 2, delta = max - min;
    const s = delta ? delta / (1 - Math.abs(2 * l - 1)) : 0;
    return [Math.round(ColorMath.rgbToHsv(r, g, b)[0]) % 360, Math.round(s * 100), Math.round(l * 100)];
  },
  hslToRgb(h, s, l) {
    s /= 100; l /= 100;
    const f = n => {
      const k = (n + h / 30) % 12;
      return 255 * (l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1)));
    };
    return [f(0), f(8), f(4)];
  },
};

const COLOR_EDITOR_HTML =
  '<div class="sv-area"><i class="sv-knob"></i></div>' +
  '<input class="hue" type="range" min="0" max="360" step="1" aria-label="Hue">' +
  '<label class="field"><span>#</span><input data-field="hex" maxlength="7" spellcheck="false" autocomplete="off"></label>' +
  '<label class="field"><span>RGB</span>' + ["r", "g", "b"].map(name => `<input data-field="${name}" type="number" min="0" max="255">`).join("") + "</label>" +
  '<label class="field"><span>HSL</span><input data-field="h" type="number" min="0" max="360">' +
  ["s", "l"].map(name => `<input data-field="${name}" type="number" min="0" max="100">`).join("") + "</label>";

/**
 * Monta o seletor dentro de `element`, começando em `initialHex`.
 * `onPreview(hex)` é chamado a cada mudança; `onCommit(hex)`, quando o usuário solta o mouse ou confirma um campo.
 */
function attachColorEditor(element, initialHex, { onPreview, onCommit }) {
  element.innerHTML = COLOR_EDITOR_HTML;
  const area = element.querySelector(".sv-area"), knob = element.querySelector(".sv-knob"), hue = element.querySelector(".hue");
  const fields = Object.fromEntries([...element.querySelectorAll("[data-field]")].map(input => [input.dataset.field, input]));
  let [h, s, v] = ColorMath.rgbToHsv(...ColorMath.hexToRgb(initialHex));   // a cor em HSV é a referência; o resto é derivado

  const currentHex = () => ColorMath.rgbToHex(...ColorMath.hsvToRgb(h, s, v));
  const clamp = (value, max) => Math.max(0, Math.min(max, Number(value) || 0));

  function show({ preview = true } = {}) {
    const rgb = ColorMath.hsvToRgb(h, s, v).map(Math.round), hsl = ColorMath.rgbToHsl(...rgb);
    hsl[0] = Math.round(h) % 360;   // sem saturação a matiz não sai do RGB: mantém a escolhida
    const values = { hex: currentHex().slice(1), r: rgb[0], g: rgb[1], b: rgb[2], h: hsl[0], s: hsl[1], l: hsl[2] };
    for (const [name, input] of Object.entries(fields)) {
      if (input !== document.activeElement) input.value = values[name];   // não atropela o que está sendo digitado
    }
    hue.value = h;
    area.style.setProperty("--hue", h);
    knob.style.left = `${s * 100}%`;
    knob.style.top = `${(1 - v) * 100}%`;
    knob.style.background = currentHex();
    if (preview) onPreview(currentHex());
  }

  function setFromRgb(rgb, keepHue = h) {
    [h, s, v] = ColorMath.rgbToHsv(...rgb);
    if (!s || !v) h = keepHue;   // cinza ou preto: não perde a matiz
  }

  function pickFromArea(event) {
    const box = area.getBoundingClientRect();
    s = clamp((event.clientX - box.left) / box.width, 1);
    v = 1 - clamp((event.clientY - box.top) / box.height, 1);
    show();
  }

  area.addEventListener("pointerdown", event => { area.setPointerCapture(event.pointerId); pickFromArea(event); });
  area.addEventListener("pointermove", event => { if (area.hasPointerCapture(event.pointerId)) pickFromArea(event); });
  area.addEventListener("pointerup", () => onCommit(currentHex()));
  hue.addEventListener("input", () => { h = Number(hue.value); show(); });
  hue.addEventListener("change", () => onCommit(currentHex()));

  element.addEventListener("input", event => {
    const name = event.target.dataset.field;
    if (!name) return;
    if (name === "hex") {
      const typed = event.target.value.trim().replace("#", "");
      if (!/^[0-9a-f]{6}$/i.test(typed)) return;   // espera a cor completa
      setFromRgb(ColorMath.hexToRgb(typed));
    } else if ("rgb".includes(name)) {
      setFromRgb(["r", "g", "b"].map(channel => clamp(fields[channel].value, 255)));
    } else {
      const typedHue = clamp(fields.h.value, 360);
      setFromRgb(ColorMath.hslToRgb(typedHue, clamp(fields.s.value, 100), clamp(fields.l.value, 100)), typedHue);
    }
    show();
  });
  element.addEventListener("change", event => {
    if (!event.target.dataset.field) return;
    show({ preview: false });   // normaliza o campo que acabou de ser editado
    onCommit(currentHex());
  });
  element.addEventListener("keydown", event => { if (event.key === "Enter" && event.target.dataset.field) event.target.blur(); });

  show({ preview: false });
}
