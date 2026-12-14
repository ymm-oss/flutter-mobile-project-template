// 通信タブ。モックサーバーが受けたリクエストと返した応答を、新しいものから一覧にする。
// 一覧は 1 秒ごとに差分だけを読み、中身は 1 件を選んだときに読む。
// admin.js の elements、request、showStatus、formatBody、openOperation を使う。

const trafficApi = "api/traffic";

// サーバーが持つ件数と同じにする。
const trafficMaxEntries = 200;

const trafficPollMs = 1000;

const sourceLabels = {
  spec: "仕様書",
  edited: "編集した応答",
  specError: "仕様書の異常系",
  unmatched: "operation なし",
};

const trafficElements = {
  pause: document.getElementById("traffic-pause"),
  clear: document.getElementById("traffic-clear"),
  empty: document.getElementById("traffic-empty"),
  list: document.getElementById("traffic-list"),
  detail: document.getElementById("traffic-detail"),
  title: document.getElementById("traffic-title"),
  meta: document.getElementById("traffic-meta"),
  operation: document.getElementById("traffic-operation"),
  requestHeaders: document.getElementById("traffic-request-headers"),
  requestBody: document.getElementById("traffic-request-body"),
  responseHeaders: document.getElementById("traffic-response-headers"),
  responseBody: document.getElementById("traffic-response-body"),
};

let trafficEntries = [];
let trafficLastId = 0;
let trafficRunId = null;
let trafficSelectedId = null;
let trafficPaused = false;
let trafficTimer = null;
let trafficOperationKey = null;
// 一覧の読み込みに失敗して出した文言。読み込めたら、ほかの操作の文言は残して、これだけを消す。
let trafficPollError = null;

function startTraffic() {
  stopTraffic();
  renderTrafficList();
  const tick = async () => {
    if (!trafficPaused) {
      try {
        await pollTraffic();
        if (elements.status.textContent === trafficPollError) {
          showStatus("");
        }
        trafficPollError = null;
      } catch (error) {
        trafficPollError = error.message;
        showStatus(error.message, { error: true });
      }
    }
    trafficTimer = setTimeout(tick, trafficPollMs);
  };
  tick();
}

function stopTraffic() {
  clearTimeout(trafficTimer);
  trafficTimer = null;
}

// 1 秒ごとの読み込みと、行を選んだときの読み直しが重なると、同じ履歴を 2 回足す。
// 読み込み中に呼ばれたら、新しく読まずに、その読み込みを待つ。
let trafficPolling = null;
// 一覧を消すたびに増やす。消す前に送った読み込みの応答を使わないために比べる。
let trafficGeneration = 0;

function pollTraffic() {
  trafficPolling ??= fetchTraffic().finally(() => {
    trafficPolling = null;
  });
  return trafficPolling;
}

async function fetchTraffic() {
  const generation = trafficGeneration;
  const json = await request("GET", `${trafficApi}?after=${trafficLastId}`);
  // 待っている間に一覧を消したら、消す前の応答は使わない。
  if (generation !== trafficGeneration) {
    return;
  }
  // サーバーを起動し直すと、id は 1 から振り直される。
  if (trafficRunId !== null && json.runId !== trafficRunId) {
    trafficRunId = json.runId;
    resetTraffic();
    renderTrafficList();
    return fetchTraffic();
  }
  trafficRunId = json.runId;
  trafficLastId = json.lastId;
  // 増えたときだけ描き直し、選んでいる行のフォーカスを保つ。
  if (json.entries.length > 0) {
    trafficEntries = [...trafficEntries, ...json.entries].slice(-trafficMaxEntries);
    renderTrafficList();
  }
}

function resetTraffic() {
  trafficGeneration += 1;
  trafficEntries = [];
  trafficLastId = 0;
  trafficSelectedId = null;
  trafficElements.detail.hidden = true;
}

function formatTime(iso) {
  return new Date(iso).toLocaleTimeString(undefined, { hour12: false });
}

function renderTrafficList() {
  trafficElements.empty.hidden = trafficEntries.length > 0;
  trafficElements.list.replaceChildren(
    ...trafficEntries.toReversed().map((entry) => {
      const button = document.createElement("button");
      button.type = "button";
      button.setAttribute("aria-current", String(entry.id === trafficSelectedId));
      const cells = [
        ["time", formatTime(entry.time)],
        ["method", entry.method],
        ["path", entry.path],
        ["status", entry.statusCode],
        ["duration", `${entry.durationMs} ms`],
      ];
      for (const [name, text] of cells) {
        const cell = document.createElement("span");
        cell.className = name;
        cell.textContent = text;
        button.append(cell);
      }
      button.classList.toggle("failed", entry.statusCode >= 400);
      button.addEventListener("click", () => run(() => selectTraffic(entry.id), ""));
      const item = document.createElement("li");
      item.append(button);
      return item;
    }),
  );
}

function headersText(headers) {
  return Object.entries(headers)
    .map(([name, value]) => `${name}: ${value}`)
    .join("\n");
}

function bodyText(body, contentType, truncated) {
  if (body === "") {
    return "（本文なし）";
  }
  const text = truncated ? body : formatBody(body, contentType);
  return truncated ? `${text}\n…（長いため、ここまでを残しています）` : text;
}

async function selectTraffic(id) {
  // 選んでいる間に一覧の読み込みが起動し直しに気づくと、trafficRunId が新しくなり、一覧も読み直される。
  // 応答も今の一覧も、選んだときと同じサーバーのものであるときだけ、その応答を使う。
  const runIdAtSelect = trafficRunId;
  const sameRun = (runId) => runId === runIdAtSelect && trafficRunId === runIdAtSelect;
  trafficSelectedId = id;
  renderTrafficList();
  let entry;
  try {
    entry = await request("GET", `${trafficApi}/${id}`);
  } catch (error) {
    // 一時停止中などに起動し直すと、新しいサーバーにない id では見つからない。
    // 一時停止を崩さないよう、履歴は足さずに runId だけを確かめる。
    const { runId } = await request("GET", `${trafficApi}?after=${trafficLastId}`);
    if (sameRun(runId)) {
      throw error;
    }
    await pollTraffic();
    return;
  }
  // 一時停止中などに起動し直すと、同じ id で別のリクエストの中身が返る。
  if (!sameRun(entry.runId)) {
    await pollTraffic();
    return;
  }
  trafficElements.detail.hidden = false;
  trafficElements.title.textContent = `${entry.method} ${entry.path}`;
  trafficElements.meta.textContent = [
    formatTime(entry.time),
    `${entry.statusCode}`,
    sourceLabels[entry.source] ?? entry.source,
    `${entry.durationMs} ms`,
    entry.operationKey,
  ]
    .filter(Boolean)
    .join(" / ");
  trafficOperationKey = entry.operationKey;
  trafficElements.operation.hidden = entry.operationKey === null;
  trafficElements.requestHeaders.textContent = headersText(entry.requestHeaders);
  trafficElements.requestBody.textContent = bodyText(
    entry.requestBody,
    entry.requestHeaders["content-type"],
    entry.requestBodyTruncated,
  );
  trafficElements.responseHeaders.textContent = entry.responseContentType
    ? `content-type: ${entry.responseContentType}`
    : "";
  trafficElements.responseBody.textContent = bodyText(
    entry.responseBody,
    entry.responseContentType,
    entry.responseBodyTruncated,
  );
}

trafficElements.pause.addEventListener("click", () => {
  trafficPaused = !trafficPaused;
  trafficElements.pause.setAttribute("aria-pressed", String(trafficPaused));
  trafficElements.pause.textContent = trafficPaused ? "再開" : "一時停止";
});

trafficElements.clear.addEventListener("click", () => {
  run(async () => {
    await request("DELETE", trafficApi);
    resetTraffic();
    renderTrafficList();
  }, "履歴を消しました。");
});

trafficElements.operation.addEventListener("click", () => {
  if (trafficOperationKey !== null) {
    openOperation(trafficOperationKey);
  }
});
