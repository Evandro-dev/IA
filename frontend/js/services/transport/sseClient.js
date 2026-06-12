export function openSSE(
  url,
  {
    onReady,
    onPing,
    onCreated,
    onInProgress,
    onCompleted,
    onClosed,
    onError,
    onTextDelta,
    onTextDone,
    onDelta,
    onBlockOpen,
    onBlockDelta,
    onBlockSwitch,
    onBlockClose,
    onCIInProgress,
    onCIInterpreting,
    onCICodeDelta,
    onCICodeDone,
    onCICompleted,
    onAutoContinueReset,
    onContinuationRecovered,
    onFSSearching,
    onMetadataUpdate,
  } = {},
) {
  const es = new EventSource(url, { withCredentials: false });
  let finished = false;

  const parse = (event) => {
    try {
      return JSON.parse(event.data);
    } catch {
      return null;
    }
  };

  const safeClose = () => {
    try {
      es.close();
    } catch {}
  };

  const runHandler = (handler, payload, event, label) => {
    if (typeof handler !== 'function') return;

    try {
      handler(payload, event);
    } catch (error) {
      console.error(`[sseClient] handler failed for ${label}:`, error);
    }
  };

  const add = (eventName, handler) => {
    if (typeof handler !== 'function') return;
    es.addEventListener(eventName, (event) => {
      runHandler(handler, parse(event), event, eventName);
    });
  };

  add('ready', onReady);
  es.addEventListener('ping', () => runHandler(onPing, null, null, 'ping'));

  add('response.created', onCreated);
  add('created', onCreated);

  add('response.in_progress', onInProgress);
  add('in_progress', onInProgress);

  es.addEventListener('text.delta', (event) => {
    const payload = parse(event);
    runHandler(onTextDelta, payload, event, 'text.delta');
    runHandler(onDelta, payload, event, 'text.delta:legacy');
  });
  add('text.done', onTextDone);

  add('block.open', onBlockOpen);
  add('block.delta', onBlockDelta);
  add('block.switch', onBlockSwitch);
  add('block.close', onBlockClose);

  add('fs.searching', onFSSearching);
  add('metadata.update', onMetadataUpdate);

  add('ci.in_progress', onCIInProgress);
  add('ci.interpreting', onCIInterpreting);
  add('ci.code.delta', onCICodeDelta);
  add('ci.code.done', onCICodeDone);
  add('ci.completed', onCICompleted);
  add('auto_continue.reset', onAutoContinueReset);
  add('continuation.recovered', onContinuationRecovered);

  es.addEventListener('completed', (event) => {
    finished = true;
    try {
      runHandler(onCompleted, parse(event), event, 'completed');
    } finally {
      safeClose();
    }
  });

  es.addEventListener('error', (event) => {
    if (finished) {
      safeClose();
      return;
    }

    const payload = parse(event) || { title: 'Erro de conexao', status: 0 };
    try {
      runHandler(onError, payload, event, 'error');
    } finally {
      safeClose();
    }
  });

  es.addEventListener('closed', (event) => {
    finished = true;
    try {
      runHandler(onClosed, parse(event), event, 'closed');
    } finally {
      safeClose();
    }
  });

  return () => {
    finished = true;
    safeClose();
  };
}
