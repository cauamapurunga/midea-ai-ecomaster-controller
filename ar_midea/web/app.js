"use strict";
/* Painel do Ar Midea: lê o estado em /api/state, envia comandos para /api/set
   e guarda idioma e cores em /api/settings. Os textos ficam em i18n.js; os ícones, em icons.js. */

// ---------- opções fixas ----------
const MODE_ICONS = { AUTO: "auto", COOL: "snow", DRY: "droplets", FAN_ONLY: "fan", HEAT: "heat", SMART_DRY: "droplets" };
const RATE_LABELS = { LEVEL_5: "80%", LEVEL_4: "60%", LEVEL_3: "40%", LEVEL_2: "20%", LEVEL_1: "1%", GEAR_75: "75%", GEAR_50: "50%" };
const VANE_POSITIONS = ["POS_1", "POS_2", "POS_3", "POS_4", "POS_5"];   // 1 = vento mais para cima, 5 = mais para baixo
const TIMER_MINUTES = [30, 60, 120, 180, 240, 360, 480];
const COLOR_PRESETS = ["#4cc2ff", "#3fd0c9", "#6ccb5f", "#fce100", "#ff8c42", "#ff6b6b", "#ff7eb6", "#b392f0"];
// Qual texto de i18n.js nomeia cada comando no aviso "o ar não aplicou…"
const COMMAND_TEXT = {
  power: "cmdPower", mode: "cmdMode", target: "cmdTarget", fan: "cmdFan", swing: "cmdSwing", rate: "cmdRate", v_angle: "cmdVane", h_angle: "cmdSideVane",
  eco: "eco", ieco: "ai", turbo: "turbo", flash: "flash", breeze_away: "breeze", purifier: "purifier", follow_me: "followMe",
};

// ---------- ajustes ----------
const POLL_MS = 8000;
const TARGET_DEBOUNCE_MS = 650;   // espera você parar de clicar no + / − antes de enviar
const CONFIRM_MS = 4000;          // janela do segundo clique na autolimpeza
const TOAST_MS = 4200;
const AIR_LINES = 13;
const FAN_LEVEL = { SILENT: .15, LOW: .35, MEDIUM: .55, HIGH: .78, MAX: 1 };

// ---------- estado da página ----------
const $ = id => document.getElementById(id);
const card = $("card"), menu = $("menu"), colors = $("colors"), root = document.documentElement;

let state = null;           // último estado recebido do ar
let settings = null;        // tema do Windows + idioma e cores escolhidos
let settingsSignature = "";
let pending = 0;            // comandos em andamento
let draftTarget = null;     // temperatura sendo ajustada, ainda não enviada
let targetTimer = 0;
let toastTimer = 0;
let cleanArmedUntil = 0;
let editingColor = null;    // qual cor está aberta no seletor: "app", "icon" ou nenhuma
let status = ["sync", "connecting"];
let moreOpen = localStorage.getItem("more") === "1" || location.hash === "#mais";

const degrees = value => value == null ? "--" : String(Math.round(value));
const countdown = minutes => minutes >= 60 ? `${Math.floor(minutes / 60)}h${String(minutes % 60).padStart(2, "0")}` : t("minutes", { n: minutes });
const icon = (name, extra = "") => `<svg class="i ${extra}" viewBox="0 0 24 24">${ICONS[name]}</svg>`;
const aiIcon = () => '<i class="logo-mask"></i>';   // o logo (web/img/logo.png ou o do usuário), na cor do botão
const isHidden = () => window.pywebview ? window.__hidden : document.hidden;   // na bandeja quem avisa é o app
const windowsAccent = () => settings.dark ? settings.accent_light : settings.accent_dark;

// ---------- comunicação ----------
async function api(path, body) {
  const options = body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch(path, options || undefined);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || response.status);
  return data;
}

async function poll(force = false) {
  if (pending || draftTarget != null || menu.classList.contains("show") || (isHidden() && !force)) return;
  try {
    const fresh = await api("/api/state");
    if (pending || draftTarget != null) return;   // algo foi enviado enquanto esperávamos: a resposta do envio vale mais
    state = fresh;
    render();
    setStatus("ok", "connected");
  } catch {
    setStatus("err", "offline");
  }
}

async function send(changes) {
  if (!state) return;
  pending++;
  setStatus("sync", "sending");
  for (const [key, value] of Object.entries(changes)) if (key !== "self_clean") state[key] = value;   // resposta imediata na tela
  render();
  let failed = false;
  try {
    const result = await api("/api/set", changes);
    const refused = Object.keys(changes).filter(key => key in COMMAND_TEXT && result[key] !== changes[key]);
    state = result;
    if (refused.length) toast(t("refused", { list: refused.map(key => t(COMMAND_TEXT[key])).join(", ") }));
    else if (changes.self_clean) toast(t("cleanSent"));
  } catch (error) {
    failed = true;
    setStatus("err", "offline");
    toast(error.message);
  }
  pending--;
  render();
  if (!pending && !failed) setStatus("ok", "connected");
}

function setStatus(kind, textKey) {
  status = [kind, textKey];
  $("status").className = kind;
  $("status").lastElementChild.textContent = t(textKey);
}

function toast(text) {
  const el = $("toast");
  el.textContent = text;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), TOAST_MS);
}

// ---------- idioma e cores ----------
async function loadSettings() {
  try { applySettings(await api("/api/settings")); } catch { /* sem servidor: mantém como está */ }
}

async function saveSettings(changes) {
  applySettings({ ...settings, ...changes });   // mostra na hora
  try { applySettings(await api("/api/settings", changes)); } catch (error) { toast(error.message); }
}

function applySettings(fresh) {
  const signature = JSON.stringify(fresh);
  if (signature === settingsSignature) return;   // nada mudou: não redesenha (um menu pode estar aberto)
  settings = fresh;
  settingsSignature = signature;
  root.dataset.theme = settings.dark ? "dark" : "light";
  showAccent(settings.accent_app || windowsAccent());
  language = resolveLanguage(settings.lang || navigator.language);
  root.lang = language;
  translatePage();
  render();
  if (colors.classList.contains("show")) renderColorRows();
}

/** Preto ou branco, o que ler melhor sobre a cor dada. */
function readableOn(hex) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.6 ? "#000" : "#fff";
}

function translatePage() {   // textos fixos do HTML; o resto é traduzido ao desenhar
  document.querySelectorAll("[data-text]").forEach(el => { el.textContent = t(el.dataset.text); });
  document.querySelectorAll("[data-tip]").forEach(el => { el.title = t(el.dataset.tip); el.setAttribute("aria-label", el.title); });
  $("language").textContent = language.slice(0, 2).toUpperCase();
  setStatus(...status);
}

const PLUS_ICON = '<svg viewBox="0 0 10 10"><path d="M5 1.500v7M1.500 5h7"/></svg>';
const WINDOWS_ICON = '<svg viewBox="0 0 10 10"><path d="M1 1h3.500v3.500H1zM5.500 1H9v3.500H5.500zM1 5.500h3.500V9H1zM5.500 5.500H9V9H5.500z"/></svg>';

function swatch(color, current, label) {
  const selected = (color || null) === (current || null) ? " selected" : "";
  return `<button class="swatch${selected}" data-color="${color}" title="${label}" style="--c:${color || windowsAccent()}">${color ? "" : WINDOWS_ICON}</button>`;
}

function colorRow(target, label) {
  const current = settings[`accent_${target}`];
  const custom = current && !COLOR_PRESETS.includes(current);
  const marks = (custom ? " selected" : "") + (editingColor === target ? " editing" : "");
  return `<div class="color-row" data-target="${target}"><span>${label}</span><div class="swatches">` +
    swatch("", current, t("windowsColor")) + COLOR_PRESETS.map(color => swatch(color, current, color)).join("") +
    `<button class="swatch custom${marks}" data-custom title="${t("customColor")}" style="--c:${custom ? current : "transparent"}">${custom ? "" : PLUS_ICON}</button>` +
    "</div></div>";
}

function renderColorRows() {   // só as bolinhas: o seletor aberto embaixo não é refeito (alguém pode estar digitando nele)
  const linked = settings.accent_linked;
  if (linked && editingColor === "icon") closeColorEditor();
  $("color-rows").innerHTML = colorRow("app", linked ? t("color") : t("appColor")) + (linked ? "" : colorRow("icon", t("iconColor")));
  $("same-color").checked = linked;
  $("same-color-text").textContent = t("sameColor");
}

function chooseColor(target, color) {
  const value = color || null;   // vazio = acompanhar a cor do Windows
  const both = settings.accent_linked;
  saveSettings(target === "app" ? { accent_app: value, ...(both && { accent_icon: value }) } : { accent_icon: value });
}

function showAccent(color) {
  root.style.setProperty("--acc", color);
  root.style.setProperty("--on-acc", readableOn(color));
}

function openColorEditor(target) {
  editingColor = target;
  const editor = $("color-editor");
  editor.hidden = false;
  attachColorEditor(editor, settings[`accent_${target}`] || windowsAccent(), {
    onPreview: color => { if (target === "app") showAccent(color); },   // mostra no painel enquanto a cor ainda está sendo escolhida
    onCommit: color => chooseColor(target, color),
  });
  renderColorRows();
  place(colors, $("colors-button"));
}

function closeColorEditor() {
  if (!editingColor) return;
  editingColor = null;
  $("color-editor").hidden = true;
  $("color-editor").innerHTML = "";
  showAccent(settings.accent_app || windowsAccent());   // desfaz uma prévia que não foi confirmada
}

function closeColors() {
  closeColorEditor();
  colors.classList.remove("show");
}

function toggleColors(anchor) {
  if (colors.classList.contains("show")) return closeColors();
  anchor.scrollIntoView({ block: "nearest" });
  colors.innerHTML = '<div id="color-rows"></div><div id="color-editor" hidden></div>' +
    '<label class="check"><input type="checkbox" id="same-color"><span id="same-color-text"></span></label>';
  colors.classList.add("show");
  renderColorRows();
  place(colors, anchor);
}

// ---------- ar saindo do aparelho ----------
function drawAirLines() {
  let paths = "";
  for (let i = 0; i < AIR_LINES; i++) {
    const along = i / (AIR_LINES - 1);                        // 0 = ponta esquerda da saída de ar, 1 = direita
    const x = 46 + 612 * along, y = 238 + 52 * along;
    const dx = -118 + 46 * along, dy = 178 + (i % 3) * 8;
    const delay = (i * .41 % 1.3).toFixed(2);
    paths += `<path d="M${x.toFixed(0)} ${y.toFixed(0)} c2 ${(dy * .38).toFixed(0)} ${(dx * .3).toFixed(0)} ${(dy * .74).toFixed(0)} ${dx.toFixed(0)} ${dy.toFixed(0)}" style="animation-delay:-${delay}s"/>`;
  }
  $("air-lines").innerHTML = paths;
}

function updateAir(target) {   // velocidade e cor acompanham ventilação, modo e temperatura
  const dark = root.dataset.theme !== "light";
  const coldness = 1 - (target - state.min) / (state.max - state.min);   // 1 = bem gelado
  const gap = Math.max(0, (state.indoor ?? target) - target);
  // No Auto o ar sopra mais forte quanto mais longe o ambiente está da temperatura pedida.
  const level = FAN_LEVEL[state.fan] ?? (state.fan_pct != null ? state.fan_pct / 100 : Math.min(1, .3 + gap * .14));
  const hue = state.mode === "DRY" ? 178 : 204;
  const color = state.mode === "FAN_ONLY" ? (dark ? "#d2d2d2" : "#9c9c9c")
    : `hsl(${hue} ${40 + 55 * coldness}% ${dark ? 80 - 12 * coldness : 66 - 14 * coldness}%)`;
  card.style.setProperty("--air-speed", `${(2.3 - 1.7 * level).toFixed(2)}s`);
  card.style.setProperty("--air-opacity", (.65 + .35 * level).toFixed(2));
  card.style.setProperty("--air", color);
}

// ---------- botões ----------
function tile(kind, key, iconHtml, label, { active = false, chevron = false, title = label, needsPower = true } = {}) {
  return `<button class="tile${needsPower ? " needon" : ""}${active ? " active" : ""}" data-${kind}="${key}" title="${title}">` +
    `<span class="tile-button">${iconHtml}${chevron ? icon("chev", "chevron") : ""}</span><small>${label}</small></button>`;
}
const menuTile = (key, iconName, label, title, active = false) => tile("menu", key, icon(iconName), label, { chevron: true, title, active });
const toggleTile = (key, iconHtml, text) => tile("toggle", key, iconHtml, t(text), { active: !!state[key], title: t(`${text}Tip`) });

function swingTile() {
  // Com uma única direção disponível (aparelho sem motor nas aletas laterais) vira um liga/desliga.
  if (state.swings.length <= 2) return tile("action", "swing", icon("wind"), t("oscillate"), { active: state.swing !== "OFF", title: t("swingTip") });
  return menuTile("swing", "wind", t(`swing${state.swing}`), t("swingTip"), state.swing !== "OFF");
}

function mainTiles() {
  const fan = state.fan === "CUSTOM" ? `${state.fan_pct}%` : t(`fan${state.fan}`);
  return [
    menuTile("mode", MODE_ICONS[state.mode] || "auto", t(`mode${state.mode}`), t("modeTip")),
    menuTile("fan", "fan", fan, t("fanTip")),
    swingTile(),
    state.caps.eco && toggleTile("eco", icon("leaf"), "eco"),
    !state.caps.eco && state.caps.ieco && toggleTile("ieco", aiIcon(), "ai"),
  ];
}

function moreTiles() {
  const { caps } = state;
  const cleanLabel = state.self_clean ? t("cleaning") : Date.now() < cleanArmedUntil ? t("confirm") : t("clean");
  const vane = state.v_angle === "OFF" ? t("vane") : t(`vane${state.v_angle}`);
  const sideVane = state.h_angle === "OFF" ? t("sideVane") : t("side", { n: state.h_angle.slice(-1) });
  const rate = state.rate === "OFF" ? t("rate") : t("rateShort", { value: RATE_LABELS[state.rate] || "" });
  return [
    caps.turbo && toggleTile("turbo", icon("zap"), "turbo"),
    caps.eco && caps.ieco && toggleTile("ieco", aiIcon(), "ai"),
    caps.flash && toggleTile("flash", icon("flash"), "flash"),
    caps.breeze_away && toggleTile("breeze_away", icon("waves"), "breeze"),
    caps.purifier && toggleTile("purifier", icon("shield"), "purifier"),
    caps.follow_me && toggleTile("follow_me", icon("thermo"), "followMe"),
    caps.display && toggleTile("display", icon("monitor"), "display"),
    caps.v_angle && menuTile("v_angle", "vertical", vane, t("vaneTip")),
    caps.h_angle && menuTile("h_angle", "horizontal", sideVane, t("sideVaneTip")),
    state.rates.length && menuTile("rate", "gauge", rate, t("rateTip"), state.rate !== "OFF"),
    menuTile("timer", "timer", state.timer ? countdown(state.timer) : t("timer"), t("timerTip"), state.timer > 0),
    caps.self_clean && tile("action", "clean", icon("sparkles"), cleanLabel, { active: !!state.self_clean, needsPower: false, title: t("cleanTip") }),
  ];
}

function infoLines() {
  const code = state.error;
  const isProtection = code >= FIRST_PROTECTION_CODE;
  const detail = statusCodeText(code);
  return [
    state.outdoor != null && `<span>${t("outdoor")} <b>${degrees(state.outdoor)}°</b></span>`,
    state.filter_alert && `<span class="warn">${t("filter")}</span>`,
    code ? `<span class="${isProtection ? "" : "warn"}" title="${t("codeTip")}">${t(isProtection ? "warning" : "error")} <b>${code}</b>${detail ? ` · ${detail}` : ""}</span>` : "",
    `<button id="colors-button" title="${t("colorsTip")}" aria-label="${t("colorsTip")}">${icon("palette")}</button>`,
  ];
}

function render() {
  if (!state || !settings) return;
  const on = !!state.power, target = draftTarget ?? state.target;
  const swinging = on && state.swing !== "OFF";
  card.classList.toggle("on", on);
  card.classList.toggle("swing-v", swinging && state.swing !== "HORIZONTAL");
  card.classList.toggle("swing-h", swinging && state.swing !== "VERTICAL");
  updateAir(target);

  const beep = $("beep");
  beep.innerHTML = icon(state.beep ? "bell" : "bellOff");
  beep.classList.toggle("off", !state.beep);
  beep.title = t(state.beep ? "beepOnTip" : "beepOffTip");

  $("target").textContent = degrees(target);
  $("indoor").textContent = state.indoor != null ? `${degrees(state.indoor)}°` : "--";
  $("watts").textContent = on && state.watts != null ? `${Math.round(state.watts)} W` : "";
  document.title = on ? `${degrees(target)}° · Ar Midea` : `Ar Midea · ${t("titleOff")}`;

  $("main").innerHTML = mainTiles().filter(Boolean).join("");
  $("more").innerHTML = moreTiles().filter(Boolean).join("");
  $("info").innerHTML = infoLines().filter(Boolean).join("");
  $("more").classList.toggle("show", moreOpen);
  $("info").classList.toggle("show", moreOpen);
  $("expand").classList.toggle("active", moreOpen);
  if (!moreOpen) closeColors();
  fitWindow();
}

function fitWindow() {   // modo bandeja: a janela acompanha a altura do conteúdo
  window.pywebview?.api?.fit(Math.ceil(card.scrollHeight));
}

// ---------- menus suspensos ----------
const MENUS = {   // cada opção: [valor, texto, ícone opcional]
  mode: () => state.modes.map(value => [value, t(`mode${value}`), MODE_ICONS[value]]),
  fan: () => state.fans.map(value => [value, t(`fan${value}`)]),
  swing: () => state.swings.map(value => [value, t(`swing${value}`)]),
  v_angle: () => VANE_POSITIONS.map(value => [value, t(`vane${value}`)]),
  h_angle: () => VANE_POSITIONS.map(value => [value, t("position", { n: value.slice(-1) })]),
  rate: () => state.rates.map(value => [value, value === "OFF" ? t("rateOFF") : RATE_LABELS[value] || value]),
  timer: () => [
    ...(state.timer ? [["0", t("timerCancel")]] : []),
    ...TIMER_MINUTES.map(minutes => [String(minutes), minutes < 60 ? t("minutes", { n: minutes }) : t("hours", { n: minutes / 60 })]),
  ],
  language: () => Object.entries(LANGUAGES),
};

/** Posiciona um painel flutuante acima do elemento (ou abaixo, se não couber), sem sair da janela. */
function place(panel, anchor) {
  const box = anchor.getBoundingClientRect(), width = panel.offsetWidth, height = panel.offsetHeight, gap = 4, edge = 6;
  const above = box.top - height - gap, below = Math.min(innerHeight - height - edge, box.bottom + gap);
  panel.style.left = `${Math.max(edge, Math.min(innerWidth - width - edge, box.left + box.width / 2 - width / 2))}px`;
  panel.style.top = `${Math.max(edge, above > edge ? above : below)}px`;
}

function openMenu(anchor, key) {
  const current = key === "language" ? language : state?.[key];
  menu.innerHTML = MENUS[key]().map(([value, label, iconName]) =>
    `<button data-value="${value}" class="${current === value ? "selected" : ""}">${iconName ? icon(iconName) : ""}${label}</button>`).join("");
  menu.dataset.key = key;
  menu.classList.add("show");
  anchor.classList.add("open");
  place(menu, anchor);
}

function closeMenu() {
  menu.classList.remove("show");
  document.querySelectorAll(".open").forEach(el => el.classList.remove("open"));
}

function chooseOption(option) {
  const key = menu.dataset.key, value = option.dataset.value;
  closeMenu();
  if (key === "language") saveSettings({ lang: value });
  else if (key === "timer") send({ timer: Number(value) });
  else if (state[key] !== value) send({ [key]: value });
}

// ---------- ações ----------
const ACTIONS = {
  swing() {
    send({ swing: state.swing === "OFF" ? state.swings.find(value => value !== "OFF") : "OFF" });
  },
  clean() {   // pede um segundo clique: o ciclo é longo e desliga o ar no fim
    if (state.self_clean) return;
    if (Date.now() < cleanArmedUntil) {
      cleanArmedUntil = 0;
      send({ self_clean: true });
    } else {
      cleanArmedUntil = Date.now() + CONFIRM_MS;
      render();
      setTimeout(render, CONFIRM_MS + 100);
    }
  },
};

function setTarget(value) {
  if (!state) return;
  draftTarget = Math.round(Math.min(state.max, Math.max(state.min, value)));
  render();
  clearTimeout(targetTimer);
  targetTimer = setTimeout(async () => {
    const sent = draftTarget;
    await send({ target: sent });
    if (draftTarget === sent) draftTarget = null;
    render();
  }, TARGET_DEBOUNCE_MS);
}

// ---------- eventos ----------
document.addEventListener("click", event => {
  const target = event.target;
  const option = target.closest("#menu button");
  if (option) return chooseOption(option);

  if (target.closest("#colors")) {   // dentro do painel de cores
    const chosen = target.closest("button.swatch");
    if (!chosen) return;
    const row = chosen.closest(".color-row").dataset.target;
    if ("custom" in chosen.dataset && editingColor !== row) return openColorEditor(row);   // o "+" abre o seletor…
    closeColorEditor();                                                                    // …e qualquer outro clique o fecha
    if ("custom" in chosen.dataset) renderColorRows();
    else chooseColor(row, chosen.dataset.color);
    place(colors, $("colors-button"));
    return;
  }
  const opened = menu.classList.contains("show") && document.querySelector(".open");
  closeMenu();
  const paletteButton = target.closest("#colors-button");
  if (paletteButton) return toggleColors(paletteButton);
  closeColors();

  const anchor = target.closest(".tile, #language");
  if (!anchor) return;
  if (anchor.id === "language") { if (anchor !== opened) openMenu(anchor, "language"); return; }
  if (!state) return;
  const { menu: menuKey, toggle, action } = anchor.dataset;
  if (menuKey) { if (anchor !== opened) openMenu(anchor, menuKey); }
  else if (toggle) send({ [toggle]: !state[toggle] });
  else if (action) ACTIONS[action]();
});

colors.addEventListener("change", event => {
  if (event.target.id !== "same-color") return;
  const linked = event.target.checked;
  saveSettings({ accent_linked: linked, ...(linked && { accent_icon: settings.accent_app }) });
});

document.addEventListener("keydown", event => {
  if (event.key !== "Escape") return;
  if (menu.classList.contains("show")) closeMenu();
  else if (colors.classList.contains("show")) closeColors();
  else window.pywebview?.api?.hide();
});
document.addEventListener("visibilitychange", () => { if (!document.hidden) refreshNow(); });
addEventListener("blur", () => {   // modo bandeja: clicou fora, some
  closeMenu();
  closeColors();
  window.pywebview?.api?.hide();
});
addEventListener("resize", () => { closeMenu(); closeColors(); });
addEventListener("pywebviewready", () => { fitWindow(); poll(true); });

$("power").onclick = () => state && send({ power: !state.power });
$("beep").onclick = () => state && send({ beep: !state.beep });
$("warmer").onclick = () => state && setTarget((draftTarget ?? state.target) + 1);
$("colder").onclick = () => state && setTarget((draftTarget ?? state.target) - 1);
$("expand").onclick = () => {
  moreOpen = !moreOpen;
  localStorage.setItem("more", moreOpen ? "1" : "0");
  render();
};

// ---------- início ----------
function refreshNow() {   // também chamado pelo app da bandeja ao abrir a janela
  loadSettings();
  poll(true);
}

$("power").innerHTML = icon("power");
$("expand").innerHTML = icon("chev");
drawAirLines();
refreshNow();
setInterval(() => {
  poll();
  if (!isHidden()) loadSettings();   // a cor de destaque do Windows pode mudar sozinha
}, POLL_MS);
