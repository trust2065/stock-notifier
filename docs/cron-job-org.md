# cron-job.org 設定 GitHub Actions 排程

這份指南說明如何用 cron-job.org 定時觸發本 repo 的 GitHub Actions。股票和天氣通知可以共用同一個 GitHub Token，但要各自建立排程，因為它們呼叫不同的 workflow。

## 天氣通知：Lane Cove 每天早上 8 點

### 1. 建立排程

登入 [cron-job.org](https://cron-job.org/)，建立一個新 cron job。介面欄位名稱可能因版本略有不同，設定值如下：

| 欄位 | 設定 |
| --- | --- |
| Title / 名稱 | `Lane Cove weather notifier` |
| URL | `https://api.github.com/repos/trust2065/stock-notifier/actions/workflows/weather-notifier.yml/dispatches` |
| Request method / 方法 | `POST` |
| Schedule / 排程 | 每天 08:00 |
| Time zone / 時區 | `Australia/Sydney` |
| Request body / 請求內容 | `{"ref":"main"}` |

請使用上表的 `api.github.com` URL。GitHub 網頁上用來瀏覽 workflow 的 `/blob/main/...` 連結不是觸發用的 API URL。

### 2. 設定認證

最簡單的方式是複製既有的股票排程，再把 URL、名稱和排程時間改成上面的天氣設定。這樣可以沿用已設定的 GitHub Token。

若要手動新增，至少加上這個自訂 request header：

| Header 名稱 | Header 值 |
| --- | --- |
| `Authorization` | `Bearer 你的GitHubToken` |

`Bearer` 後面要有一個空格，再貼上 GitHub Token；不要輸入尖括號，也不要使用 `TELEGRAM_TOKEN`。`Accept` 和 `X-GitHub-Api-Version` 是可選的建議 header，不必為了觸發 workflow 特別新增。若 cron-job.org 的 body 設定沒有自動使用 JSON 格式，再加上 `Content-Type: application/json`。

### 3. GitHub Token 權限

股票與天氣排程可以重用同一個 GitHub Token。Fine-grained personal access token 需要：

- **Resource owner**：`...`
- **Repository access**：包含 `stock-notifier`
- **Repository permissions**：`Actions` 設為 **Read and write**

請將 Token 放在 cron-job.org 的 header 欄位，不要放進 URL 或 request body，也不要貼到聊天、文件或公開 repo。若 Token 已過期或被撤銷，請更新 cron-job.org 中的 header 值。

### 4. 測試

先在 GitHub 的 **Actions > Lane Cove weather notifier** 頁面手動執行一次，確認 workflow 和 Telegram repository secrets 可用。之後可在 cron-job.org 對此 job 執行一次測試；成功時會啟動 workflow 並傳送 Lane Cove 天氣通知。

## 股票通知排程

若也要設定股票通知，建立另一個 job，沿用相同的 Token 和 header，並替換以下設定：

| 欄位 | 股票通知設定 |
| --- | --- |
| URL | `https://api.github.com/repos/trust2065/stock-notifier/actions/workflows/stock-notifier.yml/dispatches` |
| Request method / 方法 | `POST` |
| Request body / 請求內容 | `{"ref":"main"}` |

股票通知使用哪個時區與執行時間，依你原本的排程需求設定。

## 常見錯誤

- **401 Unauthorized**：確認有設定 `Authorization` header、值的格式是 `Bearer ` 加上有效 GitHub Token，且沒有把 Telegram Token 當成 GitHub Token。
- **403 Forbidden**：確認 Token 有 `stock-notifier` repo 的 `Actions: Read and write` 權限。
- **404 Not Found**：確認 URL 使用 `api.github.com` 的 dispatch endpoint，workflow 檔名拼寫正確，且該檔案已存在於 `main` 分支。
- **沒有收到 Telegram 訊息**：先到 GitHub Actions 查看該次 workflow run 的結果，並確認 repo 的 `TELEGRAM_TOKEN` 和 `CHANNEL_ID` secrets 已設定。
