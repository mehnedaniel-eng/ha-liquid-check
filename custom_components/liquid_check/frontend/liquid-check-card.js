/*
 * Liquid-Check card for Home Assistant.
 * Shipped and registered by the liquid_check integration – no manual resource needed.
 */

const CARD_VERSION = "1.1.0";
const DOMAIN = "liquid_check";

const KEYS = {
  fill_level: "fill_level",
  content: "content",
  level: "level",
  last_measurement: "last_measurement",
  button: "start_measurement",
};

const STRINGS = {
  de: {
    content: "Inhalt",
    level: "Füllstand",
    last_measurement: "Letzte Messung",
    measure: "Messung starten",
    measuring: "Messung läuft …",
    measure_timeout: "Keine neue Messung erhalten",
    measure_error: "Messung konnte nicht gestartet werden",
    no_device: "Bitte ein Liquid-Check-Gerät auswählen.",
    no_fill:
      "Kein Füllgrad-Sensor: In den Optionen der Integration den maximalen Tankinhalt eintragen.",
    unavailable: "nicht verfügbar",
    shape_cistern: "Unterirdische Zisterne",
    shape_cylinder: "Stehender Zylinder",
    shape_rectangle: "Rechteckiger Tank",
    f_device: "Gerät",
    f_name: "Name",
    f_shape: "Behälterform",
    f_low_threshold: "Schwellwert kritisch",
    f_warning_threshold: "Schwellwert Warnung",
    f_animation: "Wellenanimation",
    f_show_last_measurement: "Letzte Messung anzeigen",
    f_entities: "Entitäten überschreiben (optional)",
    f_fill_level_entity: "Füllgrad",
    f_content_entity: "Inhalt",
    f_level_entity: "Füllstand",
    f_last_measurement_entity: "Letzte Messung",
    f_button_entity: "Messung-Button",
  },
  en: {
    content: "Content",
    level: "Level",
    last_measurement: "Last measurement",
    measure: "Start measurement",
    measuring: "Measuring …",
    measure_timeout: "No new measurement received",
    measure_error: "Could not start the measurement",
    no_device: "Please select a Liquid-Check device.",
    no_fill: "No fill level sensor: set the maximum tank content in the integration options.",
    unavailable: "unavailable",
    shape_cistern: "Underground cistern",
    shape_cylinder: "Standing cylinder",
    shape_rectangle: "Rectangular tank",
    f_device: "Device",
    f_name: "Name",
    f_shape: "Tank shape",
    f_low_threshold: "Critical threshold",
    f_warning_threshold: "Warning threshold",
    f_animation: "Wave animation",
    f_show_last_measurement: "Show last measurement",
    f_entities: "Override entities (optional)",
    f_fill_level_entity: "Fill level",
    f_content_entity: "Content",
    f_level_entity: "Level",
    f_last_measurement_entity: "Last measurement",
    f_button_entity: "Measurement button",
  },
};

const MEASURE_TIMEOUT_MS = 120000;

function t(hass, key) {
  const lang = (hass?.locale?.language || hass?.language || "en").split("-")[0];
  return (STRINGS[lang] || STRINGS.en)[key] ?? STRINGS.en[key] ?? key;
}

function uiLang() {
  return (document.documentElement.lang || navigator.language || "en").split("-")[0];
}

function ts(key) {
  return (STRINGS[uiLang()] || STRINGS.en)[key] ?? STRINGS.en[key] ?? key;
}

function isNumber(v) {
  return v !== undefined && v !== null && v !== "" && !Number.isNaN(Number(v));
}

// Tank geometry in a 120 x 170 viewBox. "body" is the fillable vessel.
const SHAPES = {
  cistern: {
    decor: `
      <rect class="ground" x="0" y="26" width="120" height="144" />
      <line class="surface" x1="0" y1="26" x2="120" y2="26" />
      <rect class="shaft" x="47" y="14" width="26" height="30" rx="2" />
      <rect class="lid" x="43" y="10" width="34" height="5" rx="1.5" />`,
    body: `<rect x="8" y="40" width="104" height="122" rx="44" />`,
    top: 40,
    bottom: 162,
  },
  cylinder: {
    decor: "",
    body: `<path d="M12 24 a48 10 0 0 1 96 0 V150 a48 10 0 0 1 -96 0 Z" />`,
    extra: `<path class="rim" d="M12 24 a48 10 0 0 0 96 0" />`,
    top: 18,
    bottom: 160,
  },
  rectangle: {
    decor: "",
    body: `<rect x="10" y="14" width="100" height="146" rx="8" />`,
    top: 14,
    bottom: 160,
  },
};

let uid = 0;

class LiquidCheckCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._id = `lc${++uid}`;
    this._measuring = null; // {startTs, previous}
    this._message = null;
    this._timer = null;
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "device", required: true, selector: { device: { integration: DOMAIN } } },
        { name: "name", selector: { text: {} } },
        {
          name: "shape",
          selector: {
            select: {
              mode: "dropdown",
              options: ["cistern", "cylinder", "rectangle"].map((value) => ({
                value,
                label: ts(`shape_${value}`),
              })),
            },
          },
        },
        {
          type: "grid",
          name: "",
          schema: [
            {
              name: "low_threshold",
              selector: { number: { min: 0, max: 100, mode: "box", unit_of_measurement: "%" } },
            },
            {
              name: "warning_threshold",
              selector: { number: { min: 0, max: 100, mode: "box", unit_of_measurement: "%" } },
            },
          ],
        },
        {
          type: "grid",
          name: "",
          schema: [
            { name: "animation", selector: { boolean: {} } },
            { name: "show_last_measurement", selector: { boolean: {} } },
          ],
        },
        {
          type: "expandable",
          name: "",
          title: ts("f_entities"),
          schema: [
            { name: "fill_level_entity", selector: { entity: { domain: "sensor" } } },
            { name: "content_entity", selector: { entity: { domain: "sensor" } } },
            { name: "level_entity", selector: { entity: { domain: "sensor" } } },
            { name: "last_measurement_entity", selector: { entity: { domain: "sensor" } } },
            { name: "button_entity", selector: { entity: { domain: "button" } } },
          ],
        },
      ],
      computeLabel: (schema) => ts(`f_${schema.name}`),
      computeHelper: () => undefined,
    };
  }

  static getStubConfig(hass) {
    const entity = Object.values(hass.entities || {}).find(
      (e) => e.platform === DOMAIN && e.device_id,
    );
    return {
      device: entity?.device_id ?? "",
      shape: "cistern",
      low_threshold: 20,
      warning_threshold: 40,
      animation: true,
      show_last_measurement: true,
    };
  }

  setConfig(config) {
    if (!config) throw new Error("Invalid configuration");
    this._config = {
      shape: "cistern",
      low_threshold: 20,
      warning_threshold: 40,
      animation: true,
      show_last_measurement: true,
      ...config,
    };
    if (!SHAPES[this._config.shape]) this._config.shape = "cistern";
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._checkMeasurement();
    this._render();
  }

  connectedCallback() {
    // Keep "x min ago" fresh.
    this._timer = setInterval(() => this._render(), 30000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._timer = null;
  }

  getCardSize() {
    return 4;
  }

  getGridOptions() {
    return { columns: 12, rows: 4, min_columns: 6, min_rows: 3 };
  }

  // ---------- entity resolution ----------

  _entityId(key) {
    const override = this._config?.[`${key}_entity`];
    if (override) return override;
    const device = this._config?.device;
    if (!device || !this._hass?.entities) return undefined;
    const tk = KEYS[key];
    const match = Object.values(this._hass.entities).find(
      (e) => e.device_id === device && e.platform === DOMAIN && e.translation_key === tk,
    );
    return match?.entity_id;
  }

  _state(key) {
    const id = this._entityId(key);
    return id ? this._hass.states[id] : undefined;
  }

  // ---------- measurement ----------

  async _startMeasurement() {
    const id = this._entityId("button");
    if (!id || this._measuring) return;
    this._message = null;
    this._measuring = {
      startTs: Date.now(),
      previous: this._state("last_measurement")?.state,
    };
    this._render();
    try {
      await this._hass.callService("button", "press", { entity_id: id });
    } catch (err) {
      this._measuring = null;
      this._message = `${t(this._hass, "measure_error")}: ${err?.message ?? err}`;
      this._render();
      return;
    }
    clearTimeout(this._measureTimeout);
    this._measureTimeout = setTimeout(() => this._checkMeasurement(), MEASURE_TIMEOUT_MS + 500);
  }

  _checkMeasurement() {
    if (!this._measuring || !this._hass) return;
    const current = this._state("last_measurement")?.state;
    if (current && current !== this._measuring.previous) {
      this._measuring = null;
      this._message = null;
      clearTimeout(this._measureTimeout);
    } else if (Date.now() - this._measuring.startTs > MEASURE_TIMEOUT_MS) {
      this._measuring = null;
      this._message = t(this._hass, "measure_timeout");
      this._render();
    }
  }

  // ---------- formatting ----------

  _fmtNumber(value, digits) {
    const locale = this._hass?.locale?.language || "de";
    return new Intl.NumberFormat(locale, {
      maximumFractionDigits: digits,
      minimumFractionDigits: 0,
    }).format(Number(value));
  }

  _fmtState(stateObj) {
    if (!stateObj || !isNumber(stateObj.state)) return t(this._hass, "unavailable");
    if (typeof this._hass.formatEntityState === "function") {
      return this._hass.formatEntityState(stateObj);
    }
    const unit = stateObj.attributes.unit_of_measurement;
    return `${this._fmtNumber(stateObj.state, 0)}${unit ? ` ${unit}` : ""}`;
  }

  _fmtLevelCm(stateObj) {
    if (!stateObj || !isNumber(stateObj.state)) return t(this._hass, "unavailable");
    const unit = stateObj.attributes.unit_of_measurement;
    const factor = unit === "cm" ? 1 : unit === "mm" ? 0.1 : 100;
    return `${this._fmtNumber(Number(stateObj.state) * factor, 0)} cm`;
  }

  _fmtRelative(stateObj) {
    if (!stateObj || !stateObj.state || stateObj.state === "unavailable") {
      return t(this._hass, "unavailable");
    }
    const ts = Date.parse(stateObj.state);
    if (Number.isNaN(ts)) return stateObj.state;
    const locale = this._hass?.locale?.language || "de";
    const rtf = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
    const diff = (ts - Date.now()) / 1000;
    const abs = Math.abs(diff);
    if (abs < 60) return rtf.format(Math.round(diff), "second");
    if (abs < 3600) return rtf.format(Math.round(diff / 60), "minute");
    if (abs < 86400) return rtf.format(Math.round(diff / 3600), "hour");
    return rtf.format(Math.round(diff / 86400), "day");
  }

  _moreInfo(entityId) {
    if (!entityId) return;
    this.dispatchEvent(
      new CustomEvent("hass-more-info", {
        detail: { entityId },
        bubbles: true,
        composed: true,
      }),
    );
  }

  // ---------- rendering ----------

  _tankSvg(percent, color) {
    const shape = SHAPES[this._config.shape];
    const p = isNumber(percent) ? Math.max(0, Math.min(100, Number(percent))) : 0;
    const height = shape.bottom - shape.top;
    const y = shape.bottom - (height * p) / 100;
    const clipId = `${this._id}-clip`;
    const animate = this._config.animation !== false;
    // Two wave periods (each 60 wide) so the translate loop is seamless.
    const wave = (amp, offset) =>
      `M${-60 + offset} ${y} ` +
      Array.from({ length: 4 })
        .map(
          (_, i) =>
            `q15 ${i % 2 ? amp : -amp} 30 0 t30 0`,
        )
        .join(" ") +
      ` V${shape.bottom + 4} H${-60 + offset} Z`;
    const ticks = [25, 50, 75]
      .map((tp) => {
        const ty = shape.bottom - (height * tp) / 100;
        return `<line class="tick" x1="112" y1="${ty}" x2="119" y2="${ty}" />`;
      })
      .join("");
    return `
      <svg viewBox="0 0 120 170" role="img" aria-label="${this._fmtNumber(p, 0)} %">
        <defs><clipPath id="${clipId}">${shape.body}</clipPath></defs>
        ${shape.decor}
        <g class="vessel-bg">${shape.body}</g>
        <g clip-path="url(#${clipId})" style="--lc-color:${color}">
          ${
            p > 0
              ? `<path class="water back ${animate ? "anim slow" : ""}" d="${wave(2.5, 15)}" />
                 <path class="water ${animate ? "anim" : ""}" d="${wave(3.5, 0)}" />`
              : ""
          }
        </g>
        <g class="vessel-line">${shape.body}</g>
        ${shape.extra ?? ""}
        ${ticks}
      </svg>`;
  }

  _render() {
    if (!this.shadowRoot || !this._config) return;
    const hass = this._hass;
    if (!hass) return;

    if (!this._config.device && !this._config.fill_level_entity) {
      this.shadowRoot.innerHTML = `<ha-card><div class="warn">${t(hass, "no_device")}</div></ha-card>`;
      return;
    }

    const fill = this._state("fill_level");
    const content = this._state("content");
    const level = this._state("level");
    const last = this._state("last_measurement");
    const buttonId = this._entityId("button");
    const button = buttonId ? hass.states[buttonId] : undefined;

    const percent = fill && isNumber(fill.state) ? Number(fill.state) : undefined;
    const { low_threshold: low, warning_threshold: warn } = this._config;
    const color =
      percent === undefined
        ? "var(--disabled-color, #9e9e9e)"
        : percent <= low
          ? "var(--error-color, #db4437)"
          : percent <= warn
            ? "var(--warning-color, #ffa600)"
            : "var(--info-color, #039be5)";

    const name =
      this._config.name ||
      (this._config.device && hass.devices?.[this._config.device]?.name_by_user) ||
      (this._config.device && hass.devices?.[this._config.device]?.name) ||
      "Liquid-Check";

    const measuring = Boolean(this._measuring);
    const buttonDisabled = !button || button.state === "unavailable" || measuring;

    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="header">${escapeHtml(name)}</div>
        <div class="body">
          <div class="vessel ${this._config.shape}" data-entity="${fill?.entity_id ?? ""}">
            ${this._tankSvg(percent, color)}
          </div>
          <div class="info">
            <div class="percent" style="color:${color}" data-entity="${fill?.entity_id ?? ""}">
              ${percent === undefined ? "–" : `${this._fmtNumber(percent, 0)}<span>%</span>`}
            </div>
            ${fill ? "" : `<div class="hint">${t(hass, "no_fill")}</div>`}
            <div class="row" data-entity="${content?.entity_id ?? ""}">
              <span class="label">${t(hass, "content")}</span>
              <span class="value">${this._fmtState(content)}</span>
            </div>
            <div class="row" data-entity="${level?.entity_id ?? ""}">
              <span class="label">${t(hass, "level")}</span>
              <span class="value">${this._fmtLevelCm(level)}</span>
            </div>
            ${
              this._config.show_last_measurement !== false
                ? `<div class="row" data-entity="${last?.entity_id ?? ""}">
                    <span class="label">${t(hass, "last_measurement")}</span>
                    <span class="value">${this._fmtRelative(last)}</span>
                  </div>`
                : ""
            }
          </div>
        </div>
        ${
          buttonId
            ? `<div class="actions">
                <button class="measure" ${buttonDisabled ? "disabled" : ""}>
                  ${measuring ? `<span class="spinner"></span>${t(hass, "measuring")}` : `<ha-icon icon="mdi:ruler"></ha-icon>${t(hass, "measure")}`}
                </button>
                ${this._message ? `<div class="message">${escapeHtml(this._message)}</div>` : ""}
              </div>`
            : ""
        }
      </ha-card>`;

    this.shadowRoot
      .querySelector("button.measure")
      ?.addEventListener("click", () => this._startMeasurement());
    this.shadowRoot.querySelectorAll("[data-entity]").forEach((el) => {
      if (!el.dataset.entity) return;
      el.classList.add("clickable");
      el.addEventListener("click", () => this._moreInfo(el.dataset.entity));
    });
  }
}

function escapeHtml(value) {
  return String(value).replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
}

const STYLE = `
  :host { display: block; }
  ha-card { height: 100%; box-sizing: border-box; padding: 16px; display: flex; flex-direction: column; gap: 12px; }
  .header { font-size: 16px; font-weight: 500; color: var(--primary-text-color); line-height: 1.2; }
  .body { display: flex; gap: 16px; align-items: center; flex: 1; min-height: 0; }
  .vessel { flex: 0 0 auto; width: 104px; }
  .vessel svg { width: 100%; height: auto; display: block; overflow: visible; }
  .vessel-bg > * { fill: var(--secondary-background-color, #f2f2f2); }
  .vessel-line > * { fill: none; stroke: var(--secondary-text-color, #727272); stroke-width: 2.5; }
  .vessel .rim { fill: none; stroke: var(--secondary-text-color, #727272); stroke-width: 1.5; opacity: .6; }
  .vessel .ground { fill: var(--divider-color, rgba(0,0,0,.12)); opacity: .5; }
  .vessel .surface { stroke: var(--secondary-text-color, #727272); stroke-width: 2; stroke-dasharray: 4 3; }
  .vessel .shaft { fill: var(--secondary-background-color, #f2f2f2); stroke: var(--secondary-text-color, #727272); stroke-width: 2; }
  .vessel .lid { fill: var(--secondary-text-color, #727272); }
  .vessel .tick { stroke: var(--secondary-text-color, #727272); stroke-width: 1.5; opacity: .7; }
  .water { fill: var(--lc-color); opacity: .85; transition: fill .4s; }
  .water.back { opacity: .45; }
  .anim { animation: lc-wave 3.2s linear infinite; }
  .anim.slow { animation-duration: 5s; animation-direction: reverse; }
  @keyframes lc-wave { from { transform: translateX(0); } to { transform: translateX(60px); } }
  @media (prefers-reduced-motion: reduce) { .anim { animation: none; } }
  .info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 6px; }
  .percent { font-size: 40px; font-weight: 400; line-height: 1; }
  .percent span { font-size: 20px; margin-left: 2px; }
  .row { display: flex; justify-content: space-between; gap: 8px; font-size: 14px; border-bottom: 1px solid var(--divider-color, rgba(0,0,0,.12)); padding: 4px 0; }
  .row:last-child { border-bottom: none; }
  .label { color: var(--secondary-text-color); white-space: nowrap; }
  .value { color: var(--primary-text-color); font-weight: 500; text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .clickable { cursor: pointer; }
  .hint, .warn, .message { font-size: 12px; color: var(--warning-color, #ffa600); }
  .warn { font-size: 14px; }
  .actions { display: flex; flex-direction: column; gap: 6px; }
  button.measure {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    height: 40px; border-radius: 20px; border: none; cursor: pointer;
    font: inherit; font-size: 14px; font-weight: 500;
    background: var(--primary-color); color: var(--text-primary-color, #fff);
  }
  button.measure[disabled] { cursor: default; opacity: .6; }
  button.measure ha-icon { --mdc-icon-size: 18px; }
  .spinner { width: 14px; height: 14px; border-radius: 50%; border: 2px solid currentColor; border-right-color: transparent; animation: lc-spin .8s linear infinite; }
  @keyframes lc-spin { to { transform: rotate(360deg); } }
`;

if (!customElements.get("liquid-check-card")) {
  customElements.define("liquid-check-card", LiquidCheckCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "liquid-check-card",
    name: "Liquid-Check",
    description: "Tank level with content, level and measurement button",
    preview: true,
    documentationURL: "https://github.com/mehnedaniel-eng/ha-liquid-check",
  });
  console.info(`%c LIQUID-CHECK-CARD %c ${CARD_VERSION} `, "background:#039be5;color:#fff", "");
}
