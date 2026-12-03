// モックサーバーの管理画面。operation ごとに、正常系か異常系の応答と、遅延を設定する。
// 応答は、仕様書のステータスコードを選んで example を編集欄に入れ、必要なら編集する。
// 編集しなければ、仕様書の応答を返す。
// ビルドせずに動くよう、ブラウザーの標準の機能だけで書く。
// 通信タブは traffic.js、プロファイルは profile.js にある。このファイルの関数を使うため、
// あとに読み込む。

const api = "api/operations";

const elements = {
  status: document.getElementById("status"),
  operations: document.getElementById("operations"),
  editor: document.getElementById("editor"),
  title: document.getElementById("editor-title"),
  form: document.getElementById("settings-form"),
  statusSelect: document.getElementById("status-select"),
  customStatusLabel: document.getElementById("custom-status-label"),
  responseStatus: document.getElementById("response-status"),
  responseContentType: document.getElementById("response-content-type"),
  responseBody: document.getElementById("response-body"),
  delay: document.getElementById("delay"),
  reset: document.getElementById("reset"),
  resetAll: document.getElementById("reset-all"),
  operationActions: document.getElementById("operation-actions"),
  tabs: document.querySelectorAll(".tab"),
};

const defaultContentType = "application/json; charset=utf-8";

// ステータスコードの選択肢で、仕様書にないコードを入力するときの値。
const otherStatus = "other";

// 最後に編集欄に入れた仕様書の応答。編集したかどうかを、これと比べて決める。
let filled = null;

let operations = [];

// 開いているタブと、選んでいる operation のキー。再読み込みしても同じ画面を開けるよう、
// URL の # に置く（#/traffic、#/operations/<キー>）。#<キー> も operation として読む。
// # を読めないときは、どの operation も選んでいないものとして扱う。
const trafficHash = "#/traffic";
const operationsHash = "#/operations/";
let selectedKey = (() => {
  const hash = location.hash;
  if (hash === trafficHash) {
    return "";
  }
  try {
    return decodeURIComponent(
      hash.startsWith(operationsHash) ? hash.slice(operationsHash.length) : hash.slice(1),
    );
  } catch {
    return "";
  }
})();

function showStatus(message, { error = false } = {}) {
  elements.status.textContent = message;
  elements.status.classList.toggle("error", error);
}

async function request(method, path, body) {
  const response = await fetch(path, {
    method,
    headers: body === undefined ? {} : { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) {
    return null;
  }
  const json = await response.json();
  if (!response.ok) {
    throw new Error(json.message ?? `${response.status} が返りました。`);
  }
  return json;
}

function operationPath(key) {
  return `${api}/${encodeURIComponent(key)}`;
}

function isChanged(settings) {
  return settings.response !== null || settings.delayMs !== 0;
}

function replaceOperation(updated) {
  operations = operations.map((operation) => (operation.key === updated.key ? updated : operation));
}

function renderList() {
  elements.operations.replaceChildren(
    ...operations.map((operation) => {
      const button = document.createElement("button");
      button.type = "button";
      button.setAttribute("aria-current", String(operation.key === selectedKey));
      button.classList.toggle("changed", isChanged(operation.settings));
      const method = document.createElement("span");
      method.className = "method";
      method.textContent = operation.method;
      const path = document.createElement("span");
      path.textContent = operation.path;
      button.append(method, path);
      if (operation.operationId) {
        const id = document.createElement("span");
        id.className = "operation-id";
        id.textContent = operation.operationId;
        button.append(id);
      }
      button.addEventListener("click", () => select(operation.key));
      const item = document.createElement("li");
      item.append(button);
      return item;
    }),
  );
}

// JSON の本文は、編集しやすいよう字下げして表示する。
function formatBody(body, contentType) {
  if (body === null || body === undefined) {
    return "";
  }
  if (!/json/i.test(contentType ?? "")) {
    return body;
  }
  try {
    JSON.parse(body);
  } catch {
    return body;
  }
  return indentJson(body);
}

// JSON.parse で読み直すと、大きな整数の精度、1.0 の小数点、キーの順が変わる。
// 値を変えないよう、文字列の外の空白だけを入れ替える。
function indentJson(json) {
  let result = "";
  let depth = 0;
  let inString = false;
  const newline = () => `\n${"  ".repeat(depth)}`;
  for (let i = 0; i < json.length; i++) {
    const char = json[i];
    if (inString) {
      result += char;
      if (char === "\\") {
        i++;
        result += json[i];
      } else if (char === '"') {
        inString = false;
      }
      continue;
    }
    switch (char) {
      case '"':
        inString = true;
        result += char;
        break;
      case "{":
      case "[": {
        // 空のオブジェクトと配列は、1 行のままにする。
        const empty = json.slice(i + 1).match(/^\s*[}\]]/);
        if (empty) {
          result += char + json[i + empty[0].length];
          i += empty[0].length;
          break;
        }
        depth++;
        result += char + newline();
        break;
      }
      case "}":
      case "]":
        depth--;
        result += newline() + char;
        break;
      case ",":
        result += char + newline();
        break;
      case ":":
        result += ": ";
        break;
      case " ":
      case "\t":
      case "\n":
      case "\r":
        break;
      default:
        result += char;
    }
  }
  return result;
}

function selectedOperation() {
  return operations.find((operation) => operation.key === selectedKey);
}

function isError() {
  return elements.form.elements.kind.value === "error";
}

function isErrorStatus(statusCode) {
  return statusCode < 200 || statusCode > 299;
}

// 正常系か異常系の、仕様書にある応答。
function specResponses(operation) {
  if (isError()) {
    return operation.errorResponses;
  }
  return operation.response.statusCode == null ? [] : [operation.response];
}

function specResponseOf(operation, statusCode) {
  return specResponses(operation).find((response) => response.statusCode === statusCode);
}

// [statusCode] の仕様書の応答を編集欄に入れる。仕様書になければ、空の応答を入れる。
function fillFromSpec(operation, statusCode) {
  const spec = specResponseOf(operation, statusCode);
  const contentType = spec?.contentType ?? defaultContentType;
  let body = spec?.body ?? "";
  if (!spec && isError()) {
    body = '{\n  "message": ""\n}';
  }
  fillEditedResponse(operation, { statusCode, contentType, body });
  filled = {
    statusCode,
    fromSpec: spec !== undefined,
    contentType: elements.responseContentType.value,
    body: elements.responseBody.value,
  };
}

// 正常系と異常系を切り替えたときは、仕様書の最初の応答を入れる。
function fillFirstSpec(operation) {
  const first = specResponses(operation)[0];
  fillFromSpec(operation, first?.statusCode ?? (isError() ? 500 : 200));
}

function fillEditedResponse(operation, { statusCode, contentType, body }) {
  setStatusCode(operation, statusCode);
  elements.responseContentType.value = contentType;
  elements.responseBody.value = formatBody(body, contentType);
}

// JSON の本文は、字下げの違いを無視して比べる。値を変えないよう、indentJson でそろえる。
function sameBody(a, b, contentType) {
  if (/json/i.test(contentType)) {
    try {
      JSON.parse(a);
      JSON.parse(b);
      return indentJson(a) === indentJson(b);
    } catch {
      // JSON として読めなければ、文字列のまま比べる。
    }
  }
  return a === b;
}

function isEdited() {
  const contentType = elements.responseContentType.value;
  return (
    filled === null ||
    currentStatusCode() !== filled.statusCode ||
    contentType !== filled.contentType ||
    !sameBody(elements.responseBody.value, filled.body, contentType)
  );
}

function currentStatusCode() {
  const value = elements.statusSelect.value;
  return Number(value === otherStatus ? elements.responseStatus.value : value);
}

// 仕様書にあるコードなら選択肢から選び、なければ「そのほか」に入力する。
function setStatusCode(operation, statusCode) {
  const spec = specResponseOf(operation, statusCode);
  elements.statusSelect.value = spec ? `${statusCode}` : otherStatus;
  elements.responseStatus.value = spec ? "" : statusCode;
  updateCustomStatus();
}

function updateCustomStatus() {
  const custom = elements.statusSelect.value === otherStatus;
  elements.customStatusLabel.hidden = !custom;
  // 隠した入力欄は、フォームの検査から外す。
  elements.responseStatus.disabled = !custom;
}

function renderStatusOptions(operation) {
  const options = [
    ...specResponses(operation).map((response) => [
      `${response.statusCode}`,
      [response.statusCode, response.description].filter(Boolean).join(" "),
    ]),
    [otherStatus, "そのほか（入力する）"],
  ];
  elements.statusSelect.replaceChildren(
    ...options.map(([value, label]) => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = label;
      return option;
    }),
  );
}

// example がない仕様書の応答を選んでいるときは、空のまま保存すると 501 を返すことを示す。
function updateBodyPlaceholder(operation) {
  const spec = specResponseOf(operation, currentStatusCode());
  elements.responseBody.placeholder = spec?.missing
    ? `仕様書に example がないため、空のまま保存すると 501 を返します。\n${spec.missing}`
    : "";
}

function renderEditor() {
  const operation = selectedOperation();
  if (!operation) {
    elements.editor.hidden = true;
    return;
  }
  elements.editor.hidden = false;
  elements.title.textContent = operation.operationId
    ? `${operation.key}（${operation.operationId}）`
    : operation.key;

  const { response } = operation.settings;
  const error =
    response?.type === "specError" ||
    (response?.type === "edited" && isErrorStatus(response.statusCode));
  elements.form.elements.kind.value = error ? "error" : "success";
  updateKind(operation);
  if (response?.type === "edited") {
    fillEditedResponse(operation, response);
    filled = null;
  } else if (response?.type === "specError") {
    fillFromSpec(operation, response.statusCode);
  } else {
    fillFirstSpec(operation);
  }
  updateBodyPlaceholder(operation);
  elements.delay.value = operation.settings.delayMs;
}

function updateKind(operation) {
  const error = isError();
  elements.responseStatus.min = error ? 300 : 200;
  elements.responseStatus.max = error ? 599 : 299;
  renderStatusOptions(operation);
}

function select(key) {
  selectedKey = key;
  history.replaceState(null, "", `${operationsHash}${encodeURIComponent(key)}`);
  showStatus("");
  renderList();
  renderEditor();
}

// タブを切り替える。通信タブを開いている間だけ、履歴を読みに行く。
function showTab(name) {
  for (const tab of elements.tabs) {
    if (tab.dataset.tab === name) {
      tab.setAttribute("aria-current", "page");
    } else {
      tab.removeAttribute("aria-current");
    }
    document.getElementById(`tab-${tab.dataset.tab}`).hidden = tab.dataset.tab !== name;
  }
  elements.operationActions.hidden = name !== "operations";
  showStatus("");
  if (name === "traffic") {
    history.replaceState(null, "", trafficHash);
    startTraffic();
  } else {
    stopTraffic();
    history.replaceState(
      null,
      "",
      selectedKey ? `${operationsHash}${encodeURIComponent(selectedKey)}` : location.pathname,
    );
  }
}

// operation タブで [key] の設定を開く。通信タブから使う。
function openOperation(key) {
  showTab("operations");
  select(key);
  elements.editor.scrollIntoView();
}

function readEditedResponse() {
  return {
    statusCode: currentStatusCode(),
    contentType: elements.responseContentType.value,
    body: elements.responseBody.value,
  };
}

function readResponse() {
  const edited = readEditedResponse();
  if (!Number.isInteger(edited.statusCode) || isErrorStatus(edited.statusCode) !== isError()) {
    throw new Error(
      isError()
        ? "異常系のステータスコードには 300 から 599 を指定してください。"
        : "正常系のステータスコードには 200 から 299 を指定してください。",
    );
  }
  if (isEdited()) {
    return { type: "edited", ...edited };
  }
  if (filled.fromSpec) {
    return isError() ? { type: "specError", statusCode: edited.statusCode } : null;
  }
  // 仕様書に正常系の応答がなく、空の応答を入れただけなら、既定の応答（501）のままにする。
  return isError() ? { type: "edited", ...edited } : null;
}

function readSettings() {
  return { response: readResponse(), delayMs: Number(elements.delay.value) };
}

async function run(action, message) {
  try {
    await action();
    showStatus(message);
  } catch (error) {
    showStatus(error.message, { error: true });
  }
}

async function load() {
  const json = await request("GET", api);
  operations = json.operations;
  renderList();
  renderEditor();
}

// 正常系と異常系を切り替えたときは、仕様書の最初の応答を編集欄に入れ直す。
elements.form.addEventListener("change", (event) => {
  const operation = selectedOperation();
  if (operation && event.target.name === "kind") {
    updateKind(operation);
    fillFirstSpec(operation);
    updateBodyPlaceholder(operation);
  }
});

// 仕様書のステータスコードを選んだときは、その応答を編集欄に入れる。
// 「そのほか」を選んだときは、編集欄をそのままにして、コードを入力してもらう。
elements.statusSelect.addEventListener("change", () => {
  const operation = selectedOperation();
  if (!operation) {
    return;
  }
  if (elements.statusSelect.value === otherStatus) {
    updateCustomStatus();
    elements.responseStatus.focus();
  } else {
    fillFromSpec(operation, Number(elements.statusSelect.value));
  }
  updateBodyPlaceholder(operation);
});

elements.form.addEventListener("submit", (event) => {
  event.preventDefault();
  run(async () => {
    replaceOperation(await request("PUT", operationPath(selectedKey), readSettings()));
    renderList();
    renderEditor();
  }, "保存しました。");
});

elements.reset.addEventListener("click", () => {
  run(async () => {
    replaceOperation(await request("DELETE", operationPath(selectedKey)));
    renderList();
    renderEditor();
  }, "既定に戻しました。");
});

elements.resetAll.addEventListener("click", () => {
  run(async () => {
    await request("DELETE", api);
    await load();
  }, "すべての operation を既定に戻しました。");
});

for (const tab of elements.tabs) {
  tab.addEventListener("click", () => showTab(tab.dataset.tab));
}

// traffic.js と profile.js を読み込んでから始める。
document.addEventListener("DOMContentLoaded", () => {
  run(load, "");
  run(loadProfiles, "");
  if (location.hash === trafficHash) {
    showTab("traffic");
  }
});
