# 五色かさねを動かす

ZIPを展開し、最上位の **index.html** を Chrome で開いてください。プレビューは WebGL 2 を使用します。画像、モデル、描画エンジンは同梱しています。

## 操作

| やりたいこと | 入力 |
| --- | --- |
| 一通り見る | 「デモ再生」。顔、視線、口、まばたき、髪、眼鏡が動きます。「デモ停止」で初期状態に戻ります。 |
| 顔を向ける | 絵をドラッグ、または「顔の向き」の上下・左右を調整します。絵にフォーカスを移すと矢印キーでも操作できます。左右は最大20度、上下は最大14度です。 |
| 視線を動かす | 「視線」の上下・左右を調整します。顔を止めたまま虹彩が移動します。 |
| 半目・閉じ目にする | 「目の開き」を50%・0%にします。「まばたき」で一度だけ閉じて開きます。 |
| 話す | 「口パク」で発話に似せた開閉を繰り返します。もう一度押すと止まります。「口の開き」で途中の形も見られます。入力は無音のデモ波形です。 |
| 髪を揺らす | 「髪を揺らす」で風を一度当てます。頭を左右に振って止めると、横髪・前髪・アホ毛が遅れて戻ります。 |
| 眼鏡を外す | 「眼鏡」のチェックを外します。チェックを戻すとかけ直します。 |

虹彩の色が付いた部分だけ緑を少し強めました。眼鏡の支点は元絵のブリッジ中央（659, 485 px）です。左右のリムとブリッジに共通の変換をかけ、斜めを向いたときにもフレームの形を保ちます。修正前後の比較は verification/glasses-comparison.jpg にあります。

## 肩のｽﾀｯｸﾁｬﾝ

かさねの右肩（画面左）のフードに両足を合わせました。添付写真をもとに描いた筐体と足元の影を上半身に重ねているので、顔を振っても肩に乗ったままです。「表情」を選ぶと、ｽﾀｯｸﾁｬﾝも笑顔・驚き・困り顔・ウインクに切り替わります。画面と筐体が同じ首軸で小さく傾き、台座は肩に残ります。「通常」で点目と横線の口に戻ります。「デモ再生」でも表情を順に切り替えます。「肩のｽﾀｯｸﾁｬﾝ」で表示を切り替えられます。5表情の肩の拡大は verification/companion-faces.png にあります。配置は production/stackchan_mount.py、元写真・生成指示・透過原画は production/stackchan/ に収録しています。

## 表情差分

「表情」で通常・笑顔・驚き・困り顔・ウインクを選べます。姿勢を調整したまま表情を切り替えられます。「初期状態に戻す」で通常顔に戻ります。モデル本体には目・口の差分と眉のパラメーターを収録しています。

正面のバストアップは expressions/ に表情別の透過PNGとして保存しました。verification/presets.jpg で顔を比較できます。verification/presets.mp4 は表情の切り替えを収録した動画です。

## 同梱ファイル

- **models/kasane/** に Keshin2D 用の model.json と parts/ の透過PNGがあります。同じ版の Keshin2D 本体で肩の画面まで連動させる場合は、models/kasane/ と同梱の production/upstream/js/avatar.js（本体側の配置先は js/avatar.js）を組にして使います。同梱エンジンは、表情差分の透明度を首の物理レイヤーにも適用します。公式ビューアの起動はリポジトリのルートから `python tools/serve.py --model kasane` を実行します。
- **verification/** にブラウザから録った kasane.gif、元絵との比較、9方向、眼鏡の着脱と表情の拡大、公式ビューアの確認画像があります。
- **production/reference.png** が受け取った元絵です。head/ に下地と髪の生成画像4枚、各プロンプト、生成設定をまとめました。features/ に眼鏡、目、口の切り出しと補筆の設定があります。
- **production/head/layout.json** と **production/features/layout.json** に各PNGの左上位置と寸法があります。元絵の左上を原点とし、右と下が正です。目の輪郭は features/guides.json、髪の支点は head/layout.json、モデル座標への変換は build_model.py にあります。
- **production/upstream/** にオフラインプレビューの再構築で使う Keshin2D ソースを収録しました。元リポジトリは [rotejin/Keshin2D](https://github.com/rotejin/Keshin2D/tree/028bd9a61c1f65f2b73f2a41460ba01eb9221dee) です。MITライセンスを同梱しています。

## 作り直す

展開先で次を実行します。頭部下地、眼鏡を外した絵、髪、後頭部は生成済みのPNGを入力に使います。同梱の入力から別フォルダーで再構築し、モデル用・プレビュー用のファイルが配布版とバイト単位で一致することを照合しました。生成時のプロンプトと設定は production/head/generation.json からたどれます。元絵の服・文字・瞳などは切り出して使い、口の中とまつ毛の変形用輪郭はスクリプトに記録しています。

```powershell
python -m pip install Pillow==13.0.0 numpy==2.5.3 opencv-python-headless==5.0.0.93
python production/head/build.py
python production/features/build.py production/reference.png
python production/stackchan/build.py
python production/stackchan_mount.py
python production/build_model.py
python production/build_runtime.py
```

## ブラウザでの検証

Windows の Google Chrome 157 で展開先の index.html を直接開き、デモ、ドラッグ、矢印キー、各スライダー、まばたき、口パク、風、眼鏡のチェックを操作しました。配布プレビューの起動から録画まで、外部HTTPリクエストとJavaScript例外は0件でした。幅390pxの表示でも横スクロールが発生しないことを確認しました。公式ビューアでは同じモデルを localhost から読み込み、正面・左上・右下・半目と開口を撮影しました。

二重の線は淡い褐色で描き、目を閉じるにつれて薄くしています。眼鏡あり・なしの閉じ目と途中の形は verification/eyelids.jpg で見られます。まつ毛は瞼の曲線に合わせて変形し、閉じるにつれて虹彩が隠れます。眼鏡を外した正面、半目、閉じ目を同じ位置と縮尺で並べたのが verification/expressions.jpg です。口元は閉じ口、小さな開口、大きな開口を同じ中心に合わせています。747 × 656 pxのブラウザ画像で、閉じ口と最大開口の暗い輪郭の中心を比べると、横に1 px、縦に1.5 px動きました。左上に向けた姿勢では、顎の後ろと首の脇の間にわずかに背景が見えます。

確認画像を撮り直すには、Chrome と Node.js 22 以上を用意して次を実行します。撮影処理は専用の一時プロファイルで Chrome を起動し、終了時に閉じます。日本語ラベルの描画には Windows のメイリオを使います。

```powershell
node production/check-browser.mjs
python production/make-evidence.py kasane-browser-frames
python production/export-expressions.py kasane-browser-frames
```
