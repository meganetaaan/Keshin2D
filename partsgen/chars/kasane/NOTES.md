# 五色かさね

リポジトリのルートで `python tools/serve.py --model kasane` を実行すると、本家ビューアで五色かさねを開けます。

## モデルを書き出す

Python 環境に Pillow、NumPy、OpenCV を入れ、リポジトリのルートで実行します。制作時に使ったバージョンは `head/generation.json` にあります。

```sh
python -I partsgen/tools/pipeline.py model kasane
```

`char.json` の `model_builder` が有効なので、パイプラインはこのフォルダーの `build_model.py` を使います。スクリプトは同梱した原画から透過パーツを生成し、作業フォルダーの `model_out/` に配置情報とモデルを書き出します。パイプラインは生成に成功すると `model.json` と `parts/` を `models/kasane/` にコピーします。別名で比較用モデルを作るには `model kasane kasane_test` と指定してください。

## 元絵と位置合わせ

- `reference.png` は正面の元絵です。各フォルダーの `layout.json` は制作時の位置合わせで、元絵の左上が原点です。再生成時の記録は作業フォルダーの `model_out/*-layout.json` に出ます。
- `head/` に頭部の下地、眼鏡なしの顔、髪と後頭部の絵、生成プロンプトを収録しています。この版の頭・服・髪は `head/cel-body.png` と `head/cel-hair.png` を登録して書き出します。
- `features/` のトレースとマスクから眼鏡、白目、虹彩、まつ毛、口を描きます。開眼、閉眼、笑顔とウインクのまつ毛は、最後に `lashes/` の絵に差し替えます。5 母音には大きな開口、小さな開口、笑顔、丸い口の素材を使い、口の中心を支点に母音ごとの幅と高さを決めています。5 表情の透過見本は `expressions/` にあります。
- `stackchan/` に相棒の参考写真、生成プロンプトと原画があります。筐体を台座、頭、表情画面に分け、かさねの右肩に配置します。`char.json` の `physics` が首の支点と表情別の角度を、`accessories` が着脱するレイヤーをまとめています。

## チワちゃんに合わせた描き直し

[描き直し前後とチワちゃんの比較](verification/style-comparison.jpg)の右が、標準ビューアに読み込んだ今回のモデルです。[正面基準画](style/chiwa-style-key.png)をもとに、前髪の光をひと続きの帯にまとめ、フードと袖の折れ目を境界のはっきりした影にしました。丸眼鏡と上まつ毛が重なる部分ではリムを細くしています。肩の相棒は基準画から筐体と台座を採り、首が傾いたときに見える奥を描き足しました。

[動画](verification/native-viewer.mp4)では、表情の選択、相棒と眼鏡の着脱、顔と視線の向き、半目・閉じ目、髪の揺れ、口パクを順に操作しています。[表情別の顔と相棒](verification/native-expressions.jpg)・[5母音](verification/native-vowels.png)・[正面の透過PNG](expressions/)も標準ビューアから書き出しました。

## 動きの初期値

`char.json` の `motionDefaults` は髪と飾り、体、瞳の動きの倍率です。向きの上限は `tune`、位置と倍率は `view` で指定します。ブラウザに以前の調整値が残っている場合は「好みを全部もとに戻す」と「配置を戻す」で初期値を確認できます。
