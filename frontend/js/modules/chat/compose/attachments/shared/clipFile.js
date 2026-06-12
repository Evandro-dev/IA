export function createClipFile(clip = {}) {
  return new File(
    [String(clip?.text || '')],
    clip?.filename || 'clip.txt',
    { type: 'text/plain' },
  );
}

export function createClipFiles(clips = []) {
  return (Array.isArray(clips) ? clips : []).map((clip) => createClipFile(clip));
}
