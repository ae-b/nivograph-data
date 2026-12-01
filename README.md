# nivograph-data

個人用。アメダスと気象モデル値を毎日取得して蓄積するだけのリポジトリ（判定・予報は行わない）。

- `collector/collect.py` … アメダス白馬(48141)と Open-Meteo(jma_seamless) を取得し `data/` に保存
- `.github/workflows/collect.yml` … 毎日 06:13 JST に実行してコミット
- `data/latest.json` … 直近14日の実測と7日先までのモデル値（まとめ）

出典: 気象庁アメダス、Open-Meteo.com (CC BY 4.0)
