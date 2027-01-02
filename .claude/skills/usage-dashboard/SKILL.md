---
name: usage-dashboard
description: 以儀表板模式列出 Claude 與 ChatGPT 的使用額度（API 用量、費用、訂閱方案剩餘額度與重置時間）。當使用者說「查額度」「用量儀表板」「usage dashboard」「Claude / ChatGPT 還剩多少」時使用。
---

# 用量儀表板（Claude & ChatGPT）

產生一份自成一體的 HTML 儀表板，並回報重點數字。

## 資料來源（務必向使用者說明限制）

| 類別 | Claude | ChatGPT / OpenAI |
|---|---|---|
| API 用量與費用（可自動抓） | Anthropic Admin API（`ANTHROPIC_ADMIN_KEY`，`sk-ant-admin...`） | OpenAI Usage / Costs API（`OPENAI_ADMIN_KEY`） |
| 訂閱方案額度（Pro / Max / Plus / Pro） | 無公開 API，需手動填入 | 無公開 API，需手動填入 |

訂閱額度的取得方式：
- Claude：claude.ai 設定 → 用量，或在 Claude Code 輸入 `/usage`。
- ChatGPT：點頭像 → 設定 → 方案／用量，或選模型時看到的剩餘次數提示。

請使用者把看到的數字寫進 `quota.json`（範例見下），腳本會畫成進度條。

## 步驟

1. 確認環境變數：`ANTHROPIC_ADMIN_KEY`、`OPENAI_ADMIN_KEY`。沒設定的供應商會顯示「未設定」，不要編造數字。
   不要把金鑰貼進對話或寫進檔案；需要時用 `request_credential`，或請使用者在環境設定中加入。
2. 若使用者提供了訂閱額度，寫入 `quota.json`：
   ```json
   {
     "claude":  [{"name": "5 小時額度", "used_pct": 42, "resets": "今天 18:00"},
                 {"name": "每週額度",   "used_pct": 67, "resets": "週日 09:00"}],
     "chatgpt": [{"name": "GPT 訊息額度", "used_pct": 30, "resets": "3 小時後"}]
   }
   ```
3. 執行：
   ```bash
   python3 -I .claude/skills/usage-dashboard/scripts/dashboard.py --days 30 --quota quota.json --out usage-dashboard.html
   ```
   先看版面可加 `--demo`（使用假資料，畫面會標示「示範資料」）。
4. 回報：各供應商近 N 天的 token 總量、費用、最高用量日，以及訂閱額度；再附上儀表板檔案路徑。
   若有供應商抓取失敗，照實轉述錯誤訊息（常見原因：不是 Admin 金鑰、網路未放行 `api.anthropic.com` / `api.openai.com`）。

## 注意

- 費用欄位單位以各家文件為準；Anthropic 的 cost_report 金額為「分」，腳本已換算成美元，首次使用請與 Console 的數字對照一次。
- 腳本只讀取用量，不會修改任何帳號設定。
- 預設時區以 UTC 分桶（API 行為），與本地日期可能差一天。
