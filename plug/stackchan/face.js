// 本家スタックチャンの顔（simple/small-face/relaxed/dog/deal-with-it）+ 吹き出しのHTMLキャンバス再実装
// deal-with-itのサングラス（252x52）と表情の飾り（emoticon.pngの必要フレームを
// 切り出した160x68シート、減色なし）は本家画像を埋め込む。他は数値の再実装。
// 数値は face-algorithm.md（stack-chan/stack-chan, Apache-2.0 からの抽出）に従う。
// 座標系は 320x240。吹き出しの角丸・しっぽの形だけベクター近似。
class HonkeFace {
  constructor(canvas) {
    this.canvas = canvas;
    canvas.width = 320; canvas.height = 240;
    this.ctx = canvas.getContext('2d');
    this.emotion = 'neutral';
    // 表情パラメータ: まぶた縁(外/内)、上端係数、下端位置、眉係数、弧係数、眼鏡位置
    this.EMO = {
      neutral:  {outer:0, inner:0, top:1,   bottom:1,   brow:1,   arc:1,   glass:0},
      happy:    {outer:0, inner:0, top:0.6, bottom:0.6, brow:1,   arc:1.2, glass:-4},
      angry:    {outer:0, inner:1, top:1,   bottom:1,   brow:1.2, arc:0.8, glass:2},
      sad:      {outer:1, inner:0, top:1,   bottom:1,   brow:-1,  arc:0.7, glass:4},
      sleepy:   {outer:1, inner:1, top:1,   bottom:1,   brow:1,   arc:0.5, glass:6},
      doubtful: {outer:0, inner:0, top:1,   bottom:1,   brow:0.8, arc:1,   glass:0}
    };
    this.emoFrom = Object.assign({}, this.EMO.neutral);
    this.emoTo = Object.assign({}, this.EMO.neutral);
    this.emoStart = -1e9;
    this.emoDur = 300; // 本家ジェスチャ遷移(120〜620ms)の中間値
    this.emoCur = Object.assign({}, this.EMO.neutral);
    this.face = 'simple';
    this.glasses = new Image();
    this.glasses.src = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAPwAAAA0CAYAAACuEFW+AAABdklEQVR4nO3dy2rDQBAEQCno/39ZOQQHTMC7QfuSuurkQwSOh6aNZpXs53meGxDha/YbAMY5Xi/2fZ/5PoCOXl/kNTwEEXgIIvAQROAhiMBDEIGHIAIPQY7yj4xROvBXOidw9fq7631gsvfnZ/5jaHgIskzD00zrKvOsxYNoeAgi8BBE4CGIwEMQgYcgv3fpZ+8xe+9ZZ/9+fGb+19Sew9DwEOTYyntbe1i4j4951vAQROAhiMBDEIGHIAIPQfaK/V3VXfrZe8yn72n/8bz7lKflVv98zP+HhocgNc/D29OvZXTVmP9aLs1fw0MQgYcgAg9BBB6CCDwEqdnDl9jTVlxfMnHPfpX5V1xfMmr+Gh6CtPi79Pa0ba3W4CXm31bX+Wt4CCLwEETgIYjAQxCBhyAt9vAlt9jT9nbjPftV5r+tM38ND0FG/H94e9p3z66yv8z/3dT5a3gIIvAQROAhiMBDEIGHICPu0lcZcB6AhZn/GBoegnwDvoRvbrpWIZ4AAAAASUVORK5CYII=';
    this.emoticon = new Image();
    this.emoticon.src = 'data:image/png;base64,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';
    this.emotionSince = performance.now();
    this.emoticonOn = true; // 表情アイコン（飾り）のありなし。既定オン
    this.mouth = 0;            // 0..1、音声レベル連動で外から渡す
    this.balloonText = null;
    this.t0 = performance.now();
    // 瞬き: 開いている時間400〜5000ms、瞬き200〜400ms
    this.blinkStart = -1;
    this.blinkDur = 0;
    this.nextBlink = this.t0 + 400 + Math.random() * 4600;
    // 視線: 300〜2000msごとにガウス分布のずれへ瞬時に跳ぶ
    this.gazeX = 0; this.gazeY = 0;
    this.nextSaccade = this.t0 + 300 + Math.random() * 1700;
  }
  setEmotion(name) {
    if (name === this.emotion) return;
    this.emotion = name;
    this.emoFrom = Object.assign({}, this.emoCur);
    this.emoTo = Object.assign({}, this.EMO[name] || this.EMO.neutral);
    this.emoStart = performance.now();
    this.emotionSince = this.emoStart;
  }
  emoParams(now) {
    var t = Math.max(0, Math.min(1, (now - this.emoStart) / this.emoDur));
    // 本家の二次イージング: t<0.5 で 2t^2、後半は 1-2(1-t)^2
    var e = t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t);
    for (var k in this.emoTo) this.emoCur[k] = this.emoFrom[k] + (this.emoTo[k] - this.emoFrom[k]) * e;
    return this.emoCur;
  }
  setFace(name) { this.face = name; }
  setMouth(v) { this.mouth = Math.max(0, Math.min(1, v)); }
  showBalloon(text) { this.balloonText = text; }
  hideBalloon() { this.balloonText = null; }

  blinkOpen(now) {
    if (this.blinkStart < 0 && now >= this.nextBlink) {
      this.blinkStart = now;
      this.blinkDur = 200 + Math.random() * 200;
    }
    if (this.blinkStart >= 0) {
      var p = (now - this.blinkStart) / this.blinkDur;
      if (p >= 1) {
        this.blinkStart = -1;
        this.nextBlink = now + 400 + Math.random() * 4600;
        return 1;
      }
      // 最初の25%で1→0.2へ直線、残り75%で0.2→1へ二次曲線
      if (p < 0.25) return 1 - 0.8 * (p / 0.25);
      var q = (p - 0.25) / 0.75;
      return 0.2 + 0.8 * q * q;
    }
    return 1;
  }
  updateGaze(now) {
    if (now < this.nextSaccade) return;
    this.nextSaccade = now + 300 + Math.random() * 1700;
    var u = Math.max(1e-9, Math.random());
    var r = 0.2 * Math.sqrt(-2 * Math.log(u));
    var a = Math.random() * Math.PI * 2;
    this.gazeX = Math.max(-1, Math.min(1, r * Math.cos(a)));
    this.gazeY = Math.max(-1, Math.min(1, r * Math.sin(a)));
  }
  drawEye(cx, cy, isLeft, closed, breath, radius, lidW) {
    // まぶたの窓: 本家は半径x3（simple24px、small-face12px）。dogは明示24px
    var ctx = this.ctx, W = lidW || 24;
    closed = closed * W / 24; // closedは24px基準で渡される
    var gx = Math.round(2 * this.gazeX), gy = Math.round(2 * this.gazeY);
    var x0 = cx - W / 2, y0 = cy - W / 2 + breath;
    var inner = (W + closed) / 2;
    var prm = this.emoCur;
    var vL = isLeft ? prm.outer : prm.inner;
    var vR = isLeft ? prm.inner : prm.outer;
    var hL = (closed + (inner - closed) * vL) * prm.top;
    var hR = (closed + (inner - closed) * vR) * prm.top;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(x0, y0 + hL);
    ctx.lineTo(x0 + W, y0 + hR);
    ctx.lineTo(x0 + W, y0 + W * prm.bottom);
    ctx.lineTo(x0, y0 + W * prm.bottom);
    ctx.closePath();
    ctx.clip();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(cx + gx, cy + breath + gy, radius || 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  drawMouthRect(cx, cy, minW, maxW, minH, maxH, breath) {
    var w = minW + (maxW - minW) * (1 - this.mouth);
    var h = minH + (maxH - minH) * this.mouth;
    this.ctx.fillStyle = '#ffffff';
    this.ctx.fillRect(cx - w / 2, cy + breath - h / 2, w, h);
  }
  drawRelaxed(breath) {
    var ctx = this.ctx;
    ctx.strokeStyle = '#ffffff'; ctx.lineCap = 'round';
    // 弧の目: 42x18、線幅5、中心(90,98)/(230,98)。左は端点y+2、右はy+3相当
    ctx.lineWidth = 5;
    [[90, 98, 2], [230, 98, 3]].forEach(function (e) {
      var x = e[0] - 21, y = e[1] - 9 + breath;
      ctx.beginPath();
      ctx.moveTo(x + 1, y + e[2]);
      ctx.quadraticCurveTo(x + 21, y + 18 * (ctx.__arc == null ? 1 : ctx.__arc), x + 41, y + e[2]);
      ctx.stroke();
    });
    // 弧の口: 34x15、線幅4、中心(160,148)
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(160 - 16, 148 + breath + 5.5);
    ctx.quadraticCurveTo(160, 148 + breath - 6.5, 160 + 16, 148 + breath + 5.5);
    ctx.stroke();
  }
  drawDog(closed, breath, open) {
    var ctx = this.ctx;
    this.drawEye(90, 93, true, closed, breath, 10);
    this.drawEye(230, 96, false, closed, breath, 10);
    // 眉: 楕円12x5、目中心から内側へ8・上20+開き2、傾きPI/8（angryは1.2倍、sadは逆）
    ctx.fillStyle = '#ffffff';
    [[90, 93, 1], [230, 96, -1]].forEach(function (b) {
      var d = b[2] * (ctx.__brow == null ? 1 : ctx.__brow);
      ctx.beginPath();
      ctx.ellipse(b[0] + 8 * b[2], b[1] - 20 - open * 2 + breath, 12, 5, (Math.PI / 8) * d, 0, Math.PI * 2);
      ctx.fill();
    });
    // 口と鼻: 中心(160,136)。口は幅50→70・高さ8→32、線幅3
    var cx = 160, cy = 136 + breath;
    var h = 8 + 24 * this.mouth, w = 50 + 20 * this.mouth;
    var x = cx - w / 2, y = cy - h / 2;
    ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 3; ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.bezierCurveTo(x, y + 20, cx, y + 20, cx, y);
    ctx.bezierCurveTo(cx, y + 20, x + w, y + 20, x + w, y);
    if (h > 16) {
      ctx.moveTo(x + w / 4, y + 16);
      ctx.bezierCurveTo(x + w / 8, y + h, x + w * 7 / 8, y + h, x + w * 3 / 4, y + 16);
    }
    ctx.stroke();
    // 鼻: 高さ8→24で位置が上下する
    var nh = 8 + 16 * this.mouth, ny = cy - nh / 2;
    ctx.beginPath();
    ctx.moveTo(cx - 8, ny - 16);
    ctx.quadraticCurveTo(cx, ny - 18, cx + 8, ny - 16);
    ctx.bezierCurveTo(cx + 6, ny - 4, cx - 6, ny - 4, cx - 8, ny - 16);
    ctx.closePath();
    ctx.fill();
  }
  wrapLines(text, maxW) {
    var ctx = this.ctx, lines = [], line = '';
    ctx.font = '12px -apple-system, "Hiragino Sans", sans-serif';
    for (var ch of text) {
      if (ch === '\n') { lines.push(line); line = ''; continue; }
      if (line && ctx.measureText(line + ch).width > maxW) { lines.push(line); line = ch; }
      else line += ch;
    }
    if (line) lines.push(line);
    return lines.slice(0, 8);
  }

  // 表情の飾り（emoticon）。対応は本家 emotion-control.ts の EMOTION_KEY_MAP どおり:
  // happy→heart、angry→angry、sad→tear、sleepy→sleepy、neutral/doubtful→なし。
  // 位置・大きさ・タイミング・フレーム列は本家 emoticon.ts の定義どおり。
  // シート座標は切り出し後の160x68シート内の位置。
  drawEmoticon(now) {
    if (!this.emoticonOn) return;
    if (!this.emoticon.complete || !this.emoticon.naturalWidth) return;
    var ctx = this.ctx, img = this.emoticon;
    var F = {heart:[0,0,44,38], heartSquash:[44,0,44,34], angry:[88,0,36,40],
      angryRebound:[124,0,36,40], tear:[0,40,20,28], tearSplash:[20,40,20,12],
      smallTear:[40,40,16,20], sleepyBubble:[56,40,20,24], sleepyPop:[76,40,20,16]};
    function put(f, cx, cy) { ctx.drawImage(img, f[0], f[1], f[2], f[3], cx - f[2] / 2, cy - f[3] / 2, f[2], f[3]); }
    var el = now - this.emotionSince;
    if (this.emotion === 'happy' || this.emotion === 'angry') {
      // pose: 左上(8,6)・56x56の枠、64ms刻みでフレームとオフセット列を回す
      var A = this.emotion === 'happy'
        ? {frames:[F.heart, F.heartSquash],
           seq:[1,0,0,0,0,0,0,1,1,0,0,0,0,1,1,1,1,1],
           ox:[-4,-3,-1,2,3,4,5,5,4,3,2,0,-1,-3,-4,-4,-4,-4],
           oy:[4,1,-3,-6,-7,-5,-2,1,2,-2,-4,-3,0,3,4,4,4,4]}
        : {frames:[F.angry, F.angryRebound],
           seq:[1,0,0,1,0,1,0,0,0,0,0,0,1],
           ox:[-3,0,4,1,4,1,3,1,1,1,1,0,-2],
           oy:[2,-4,-6,-3,-3,-1,-1,0,0,0,0,1,1]};
      var pose = Math.floor(el / 64) % A.seq.length;
      var fr = A.frames[A.seq[pose]];
      put(fr, 8 + 28 + A.ox[pose], 6 + (56 - 40) / 2 + A.oy[pose] + fr[3] / 2);
    } else if (this.emotion === 'sad') {
      // drop(tear): 左上(60,96)・200x66、1080ms周期、両目の下（lane 0.15/0.85）から2滴
      for (var i = 0; i < 2; i++) {
        var pr = ((el / 1080) + i * 0.5) % 1;
        if (pr >= 0.9) continue;
        var travel = Math.min(1, pr / 0.76);
        var f2 = pr >= 0.76 ? F.tearSplash : (pr >= 0.1375 ? F.tear : F.smallTear);
        var dir = i === 0 ? -1 : 1;
        put(f2, 60 + 200 * (i === 0 ? 0.15 : 0.85) + dir * (2 + 5 * travel * travel),
            96 + 14 + 36 * travel * travel);
      }
    } else if (this.emotion === 'sleepy') {
      // bubble: 左上(16,8)・60x68、1450ms周期で泡が2つ上がって弾ける
      for (var j = 0; j < 2; j++) {
        var pb = ((el / 1450) + j * 0.5) % 1;
        if (pb >= 0.91) continue;
        var tr = Math.min(1, pb / 0.8);
        var d2 = j === 0 ? -1 : 1;
        put(pb < 0.8 ? F.sleepyBubble : F.sleepyPop,
            16 + 30 + d2 * (3 + 24 * tr * (1 - tr)), 8 + 68 - 13 - 42 * tr);
      }
    }
  }
  drawBalloon() {
    if (!this.balloonText) return;
    var ctx = this.ctx;
    var x = 16, w = 288; // 左右マージン16px
    var lines = this.wrapLines(this.balloonText, w - 36); // 左右パディング18px
    var h = Math.max(44, 20 + lines.length * 12); // 行高12px、上下パディング10px
    var y = 240 - 12 - h; // 下マージン12px
    var r = 10; // 角丸はベクター近似（本家はスキン画像）
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, r);
    else ctx.rect(x, y, w, h); // 古いSafari等、roundRectが無い環境向け
    ctx.fill();
    // しっぽ: 既定のtop-left（上向き、ベクター近似）
    ctx.beginPath();
    ctx.moveTo(x + 28, y + 2);
    ctx.lineTo(x + 40, y - 12);
    ctx.lineTo(x + 52, y + 2);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = '#000000';
    ctx.font = '12px -apple-system, "Hiragino Sans", sans-serif';
    ctx.textBaseline = 'top';
    for (var i = 0; i < lines.length; i++) {
      ctx.fillText(lines[i], x + 18, y + 10 + i * 12);
    }
  }
  draw(now) {
    now = now || performance.now();
    var ctx = this.ctx;
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, 0, 320, 240);
    this.updateGaze(now);
    var open = this.blinkOpen(now);
    // 開きは12段階に量子化。閉じ量 = 24 × (12 − round(12×open)) / 12
    var closed = 24 * (12 - Math.round(12 * open)) / 12;
    // 呼吸: 周期6000ms、振幅±6px、全パーツ一律
    var ms = now - this.t0;
    var breath = Math.round(6 * Math.sin(2 * Math.PI * (ms % 6000) / 6000));
    var prm = this.emoParams(now);
    ctx.__emotion = this.emotion; ctx.__brow = prm.brow; ctx.__arc = prm.arc;
    if (this.face === 'small-face') {
      this.drawEye(96, 113, true, closed, breath, 4, 12);
      this.drawEye(152, 114, false, closed, breath, 4, 12);
      this.drawMouthRect(124, 140, 20, 36, 3, 23, breath);
    } else if (this.face === 'relaxed') {
      this.drawRelaxed(breath);
    } else if (this.face === 'dog') {
      this.drawDog(closed, breath, open);
    } else if (this.face === 'deal-with-it') {
      // サングラス画像252x52を(34,67)へ。口はsimpleと同じ
      if (this.glasses.complete && this.glasses.naturalWidth) {
        ctx.drawImage(this.glasses, 34, 67 + breath + prm.glass, 252, 52);
      }
      this.drawMouthRect(160, 148, 50, 90, 8, 58, breath);
    } else {
      this.drawEye(90, 93, true, closed, breath, 8);
      this.drawEye(230, 96, false, closed, breath, 8);
      // 口: 中心(160,148)、開くほど幅90→50・高さ8→58
      this.drawMouthRect(160, 148, 50, 90, 8, 58, breath);
    }
    try { this.drawEmoticon(now); } catch (e) { /* 飾りで例外が出ても顔は描き続ける */ }
    this.drawBalloon();
  }
}
