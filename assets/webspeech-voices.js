// 端末の声（WebSpeech）の間引き。通常版と顔カードで共通。
// 日本語→英語(US/GB/AU/CA)の順。エンジン由来の声
// (AivisSpeech/VOICEVOX/COEIROINK/SHAREVOX/Nemo)は除外し、
// Irodori [...] 形は残す。
function getWebSpeechVoices() {
  if (!('speechSynthesis' in window)) return [];
  try {
    var all = window.speechSynthesis.getVoices() || [];
    var keep = function (v) { return /^Irodori\s*\[/i.test(v.name || '') || !/(AivisSpeech|VOICEVOX|COEIROINK|SHAREVOX|Nemo)/i.test(v.name || ''); };
    var ja = all.filter(function (v) { return /^ja/i.test(v.lang || '') && keep(v); });
    var en = all.filter(function (v) { return keep(v) && /^en[-_](US|GB|AU|CA)/i.test(v.lang || ''); });
    return ja.concat(en);
  } catch (e) { return []; }
}
