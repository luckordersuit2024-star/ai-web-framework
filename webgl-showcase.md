# WebGL製品ショーケース(Three.js)レシピ

プロダクト/ブランドサイトで「最大の見せ場」を作るためのレシピ。写真素材がなくても、
プリミティブの組み合わせ+ライティングで製品を構築し、スクロールで分解・透視・再組立させる。
CDN: `https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js`(グローバル`THREE`)。

## 基本セットアップ

```js
var renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, alpha: true });
var DPR = Math.min(devicePixelRatio || 1, isMobile ? 1.5 : 2); // モバイルはDPR上限1.5
renderer.setPixelRatio(DPR);
var scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x04060b, 0.045); // 背景色と同色のフォグで奥行き
var camera = new THREE.PerspectiveCamera(38, innerWidth / innerHeight, 0.1, 100);
camera.position.set(0, 0.15, 7.2);
```

- キャンバスは `position: fixed; inset: 0; z-index: 1; pointer-events: none;` で全ページ背面に敷き、コンテンツは z-index 10 で上に載せる
- ライティング: 低いAmbient + アクセント色のPointLight(キー/リム/トップの3灯)で「黒の中に発光」を作る
- **フォールバック必須**: `new WebGLRenderer` を try/catch し、失敗時は `body.no-webgl` を付与してCSSラジアルグラデーション背景に切替

## 製品をプリミティブで組む

ヘッドフォン例: ヘッドバンド=TorusGeometry(arc PI)、イヤーカップ=Cylinder(横倒し)、
クッション=Torus、ドライバー=emissive付きCylinder。**パーツごとにメッシュを分けるのが後の演出の鍵**。

```js
var parts = [];
function addPart(mesh, pos, dir, rot, group) {
  mesh.position.copy(pos); hp.add(mesh);
  parts.push({ mesh: mesh, base: pos.clone(), dir: dir, rot: rot,
               baseRot: mesh.rotation.clone(), group: group });
}
// dir=分解時の移動ベクトル, rot=分解時の回転, group='frame'|'driver'|'chip'|'cushion'
```

## 分解→再組立(シグネチャー演出)

レンダーループで `explode`(0〜1)を各パーツに反映するだけ。ScrollTrigger側はexplode目標値を書くだけなので軽い。

```js
// render内: easeVal += (state.explode - easeVal) * 0.1;
p.mesh.position.set(p.base.x + p.dir.x * e, p.base.y + p.dir.y * e, p.base.z + p.dir.z * e);
p.mesh.rotation.set(p.baseRot.x + p.rot.x * e, ...);
```

```js
// ScrollTrigger(セクション高さ500svh前後+sticky)
// 0〜0.18分解 / 0.18〜0.82展開キープ(ステップ解説) / 0.82〜1再組立
onUpdate: function (self) {
  var p = self.progress;
  state.explode = p < .18 ? p / .18 : p < .82 ? 1 : 1 - (p - .82) / .18;
  state.hpRotY = p * Math.PI * 1.25;                    // 全体回転
  state.camZ  = 7.2 - state.explode * 1.3;              // 分解時にカメラが寄る
  // 展開中の帯を4分割してステップ解説を切替(setStep)
}
```

派手さの調整: `dir` を1.5倍、周囲の塵パーティクルを `scale(1 + e*0.55)` で爆発に反応させる。

## 解説とカメラワークをリンクさせる(Apple型)

各解説ステップの代表パーツを覚えておき、**毎フレームそのワールド座標を追跡してドリーイン**する。

```js
if (focusMesh && e > .55) {
  focusMesh.getWorldPosition(tmp);
  camDesired.set(tmp.x * .5, tmp.y * .5 + .15, state.camZ - 1.5);
  lookDesired.copy(tmp).multiplyScalar(.85);
} else { camDesired.set(0, .15, state.camZ + breathe); lookDesired.set(0,0,0); }
camera.position.lerp(camDesired, .055);
smoothLook.lerp(lookDesired, .055);
camera.lookAt(smoothLook);
```

平常時は `breathe = sin(t*0.45)*0.28` でカメラがゆっくり寄って離れる「呼吸」を入れる。

## X線ビュー(TriOrb型)

外装マテリアルを透かし、内部の発光パーツだけ見せる。スクロール(該当ステップで自動ON)+手動トグルピルの両対応にすると触って楽しい。

```js
// render内
state.xray += (Math.max(state.xrayTarget, state.xrayManual ? 1 : 0) - state.xray) * .07;
// 外装系: m.opacity = hpOpacity * (1 - state.xray * .78);
// 発光系: m.emissiveIntensity に + state.xray * 1.7;
```

マテリアルは必ず `transparent: true` で生成しておくこと。

## パーティクル波(音・水・エネルギーの可視化)

グリッド状のTHREE.Points+カスタムShaderMaterial。頂点シェーダーでsin波の合成+マウスからの波紋。

```glsl
// vertex(要点)
float e = sin(p.x*.9+uTime*1.4)*.32 + sin(p.z*1.6+uTime*1.1)*.22 + sin((p.x+p.z)*.5+uTime*.7)*.3;
float d = distance(p.xz, uMouse);
e += sin(d*3.2 - uTime*4.0) * exp(-d*.55) * 1.15;  // マウス波紋
p.y += e * uAmp;
gl_PointSize = (1.6 + (e*.5+.5)*2.6) * uPixelRatio * (5.2 / -mvPosition.z);
```

- グリッド密度: PC 230×130 / モバイル 130×75
- `blending: THREE.AdditiveBlending, depthWrite: false, transparent: true`
- uMouseはポインタNDCを平面サイズに掛けた近似でよい(厳密なunprojectは不要)
- `uAmp` をScrollTriggerで0→1.25にscrubして「満ちてくる」を作る

## 疑似ブルーム(ポストプロセス不要の発光)

canvasでラジアルグラデーションを描いてCanvasTexture化し、THREE.Sprite(Additive)を製品の背後に置く。
`opacity = 0.32 + sin(t*1.7)*0.06 + explode*0.45` で脈動+分解時にフレアが膨張。r128でUnrealBloomPassを持ち込むより軽くて確実。

## パフォーマンスとQA

- モバイル: DPR上限1.5、パーティクル半減、フォーカスプル(blur)無効
- アニメーションはレンダーループ内で状態(state)を読むだけにし、ScrollTriggerは状態を書くだけにする(1フレーム1描画を守る)
- 共有マテリアルのopacity/emissiveはループ内で毎フレーム上書きしてよい(パーツ数十個なら誤差)
