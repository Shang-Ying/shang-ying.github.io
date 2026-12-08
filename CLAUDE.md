# CLAUDE.md — 陳尚潁個人／研究室網站

這個 repo 是**個人與研究室網站的嵌入頁面**：以 HTML 寫成，由 GitHub Pages 託管（repo `Shang-Ying/shang-ying.github.io`），再嵌入 Google Sites 主站 https://sites.google.com/view/synatsu/home。

115-1 資源工程概論的網頁版簡報**不在這裡**：它留在原本的 repo `Shang-Ying/research-intro`（本機 `C:\Users\User\Desktop\research-intro`），網址 `https://shang-ying.github.io/research-intro/`（2026-12 由 `subsurface-simulation-intro` 改名，舊網址不再使用），Google Sites 的 RESEARCH 頁嵌的是它。根目錄的 `index.html` 只是轉址到 Google Sites 首頁的小頁面。

請用繁體中文和使用者溝通。

## 頁面對照

| 資料夾 | 內容 | 嵌入 Google Sites 的哪一頁 |
|---|---|---|
| `home/` | 首頁：姓名、職稱、研究領域磚塊、聯絡方式 | HOME |
| `news/` | 最新消息時間軸（**由資料檔產生，見下方**） | NEWS |
| `members/` | 研究室成員（學生卡片） | MEMBERS |
| `cv/` | 履歷 | CV |
| `life/` | LIFE 照片輪播 | LIFE |
| `index.html` | 轉址到 Google Sites 首頁 | 不嵌入 |
| `explore/`、`fonts/` | 先前的設計方案和字型挑選草稿（robots.txt 擋掉，不給搜尋引擎） | 不嵌入 |

LIFE 頁的照片輪播在 `life/`（資料檔 `life/photos.yaml`，見下方〈LIFE 照片〉）；頁面上方的社群圖示是 Google Sites 原生內容。HOME、CV 的學術連結按鈕用各網站官方 logo，檔案在 `home/img/lk/`（CV 也引用這裡）。

公開網址：`https://shang-ying.github.io/<資料夾>/`

## 發布規則（重要）

- GitHub Pages 直接從 `main` 發布，只要推 `main`：`git push origin main`。
- 舊 repo 的遠端叫 `legacy`（`research-intro`）。在 Google Sites 的嵌入網址全部換成新網址之前，舊網址的頁面還留著；換好之後再清掉舊 repo 裡的網站資料夾（要在簡報那個資料夾操作，並先問使用者）。
- 推上去等於網站立刻上線。**推送前先給使用者看改了什麼，等他同意再推。** 在本機改檔和 commit 不需要先問。
- commit 訊息用「頁面: 改了什麼」的格式，例如 `News: …`、`Home: …`、`Members: …`。

## 最新消息（News）的維護方式

**不要手改 `news/index.html` 的時間軸，也不要手改 HOME 的「最新消息」。** 請改 `news/news.yaml`，再執行：

```bash
python3 tools/build_news.py          # 重新產生 NEWS 時間軸、HOME 最新消息、各頁精簡字型
python3 tools/build_news.py --check  # 檢查以上三者是否都和 yaml／頁面內容一致
```

- 這個指令會一次更新四件事：NEWS 時間軸、HOME 的「最新消息」（取 yaml 最新三則，桌機版和手機版兩處都會更新）、根目錄的 `sitemap.xml`（見下方〈搜尋引擎〉），以及各頁的精簡字型（見下方〈字型〉）。
- 需要的 Python 套件：`pip install pyyaml fonttools brotli pillow`。

- 新的消息放在 yaml 最上面。各欄位的說明寫在 `tools/build_news.py` 開頭。
- 分類 `cat` 只能是下列其中一個：`paper` 論文、`talk` 演講、`conf` 研討會、`teach` 教學、`service` 服務、`award` 獲獎、`visit` 交流、`project` 計畫。
- 文字中的 `|` 代表中文斷行點，產生時會轉成 `<wbr>`。請標在詞和詞之間，例如 `水文地質學|課程|參訪`，手機上標題才不會從詞中間斷開。
- 地點用 `<span class="at">@ 地點</span>` 標示，會顯示成灰字。
- 論文類加上 `link:`（DOI 網址），會自動產生「Link」按鈕。
- 照片的處理：
  ```bash
  python3 tools/prep_photo.py <原始照片> 2026-12_主題_1 --caption "說明"
  ```
  - 這個指令會轉正方向、去除 EXIF 和 GPS 等資料、縮成 1800 px 大圖，並印出可以直接貼進 yaml 的內容。
  - 頁面上顯示的 900 px WebP 縮圖（`_s.webp`）、高解析度螢幕和放大檢視用的原尺寸 WebP（`_l.webp`），以及「照片」按鈕上的小方圖（`_t.webp`），都由 `build_news.py` 自動產生，不用手動做。原始 JPEG 只當來源保留，頁面不會直接載入。
  - 檔名格式：`YYYY-MM_主題_序號`。
- 頁面上方的 CSS、篩選按鈕、JS 都直接寫在 `news/index.html` 裡，要改就直接改那個檔；產生腳本只會覆寫 `<main>` 時間軸和年份跳轉列。

## LIFE 照片

```bash
python3 tools/build_life.py add <照片檔> --caption "Osaka Castle"          # 加在最後
python3 tools/build_life.py add <照片檔> --caption "Osaka Castle" --first  # 加在最前面
python3 tools/build_life.py          # 手改 life/photos.yaml（順序、說明、刪除）後重新產生
python3 tools/build_life.py --check
```

- `add` 會轉正方向、去除 EXIF／GPS，存成 `life/img/NN.webp`（長邊 1600 px）和 `NN_t.webp`（160 px 方形縮圖），並寫進 `photos.yaml`。
- `photos.yaml` 由上到下就是播放順序；刪掉一筆就不會再顯示（圖檔可以一起刪）。
- 想讓某張被 Google 圖片搜到，就在那筆加 `alt: '陳尚潁 Shang-Ying Chen …'`：頁面會用它當圖片說明，`build_news.py` 也會把有 alt 的 LIFE 照片列進 sitemap。（NEWS 照片則是在 news.yaml 用 `a:` 欄位寫含姓名的說明。）
- 頁面只會先載入目前這張和前後兩張，縮圖列捲到才載入。

## 搜尋引擎（Google 與 Google 圖片）

- `sitemap.xml` 由 `build_news.py` 產生，不要手改：列出五個頁面和簡報 `research-intro/`（在另一個 repo，但同一個網域），加上 HOME 的個人照、NEWS 所有照片（`_l.webp`），以及 LIFE 有寫 `alt` 的照片。NEWS 照片預設收起、點「照片」才載入，Google 看不到，所以靠 sitemap 告訴它。MEMBERS 是學生照片，刻意不列。
- `robots.txt` 指向 sitemap，並擋掉 `explore/`、`fonts/`、`tools/`。
- 各頁 `<head>` 有 canonical 和 og: 標籤（手寫的，網址改了要一起改）。HOME 另有 Person 結構化資料（JSON-LD，含照片、職稱、Scholar／ORCID 等連結）。
- HOME 個人照檔名是 `home/img/shang-ying-chen.webp`，alt 寫姓名和職稱；換照片時沿用這個檔名。
- 各頁 `<body>` 開頭有深藍色橫幅「陳尚潁 Shang-Ying Chen｜地下資源與智慧計算研究室　前往完整網站 ↗」（`#fullsite`），只有直接打開 GitHub 頁面時才顯示（例如從搜尋結果點進來），在 Google Sites 裡永遠隱藏。HOME 寬版的 `fit()` 會把畫布往下移橫幅的高度。使用者決定不做自動轉址（會讓 GitHub 頁面和照片從 Google 搜尋消失）。
- Google Search Console 已設定（網址前置字元資源 `https://shang-ying.github.io/`，sitemap 已提交）。根目錄的 `googlec9f2820e0e6452b4.html` 是擁有權驗證檔，**不要刪**。

## 字型

- 中文字型用自己產生的 Noto Sans TC 精簡字型（只含該頁用到的字），放在 `webfont/`，由 `tools/build_fonts.py` 產生，`build_news.py` 會自動呼叫。這是為了讓 Google Sites 嵌入頁載入更快（原本每頁要向 Google Fonts 下載 40 多個字型分片）。
- 適用 HOME、NEWS、MEMBERS、CV 四頁。各頁 `<head>` 裡的 `<style id="webfont">` 是自動產生的，不要手改。
- **手改這四頁的文字之後，也要執行 `python3 tools/build_news.py`（或 `python3 tools/build_fonts.py`）**，新出現的字才會加進精簡字型。萬一忘了也不會壞：缺的字會在頁面載入完成後，自動改從 Google Fonts 補上，只是會多下載一點。
- 字型堆疊是 `'Source Sans 3','Noto Sans TC Sub','Noto Sans TC',…`。原始字型第一次會下載到 `tools/.fontsrc/`（已在 .gitignore），授權檔在 `webfont/OFL.txt`。
- 化學式等下標請用 `<sub>`（例如 `CO<sub>2</sub>`），不要用「₂」這類下標字元：Noto Sans TC 沒有這些字，會額外向 Google 下載。

## 預覽

```bash
python3 -m http.server 8000
# 打開 http://localhost:8000/news/ 、/home/ 、/members/ 、/cv/
```

頁面是嵌在 Google Sites 的 iframe 裡顯示的，頁面會自己偵測是否在 iframe 中（加上 `framed` class）。手機和平板的版面也要檢查。

## 設計偏好（使用者明確說過的）

- 整體走**正式、精緻、有細節**的風格，不要圓潤可愛。之前把 NEWS、CV、MEMBERS 改成圓角可愛風格，被使用者認為太可愛，已經改回正式風格。
- 喜歡低調的 hover 細節，例如首頁研究領域磚塊滑過時微微轉灰。
- MEMBERS 頁：
  - 「博士生」「專題研究生」這兩組即使目前沒有人，也保留分組標題、內容留白。
  - 不要寫「尚無」「招募中」之類的佔位文字。
  - 不顯示人數。
- 每一頁的進場動畫要依視覺順序（由上到下、由左到右）逐一淡入。目前各頁已經統一，新增元素時要沿用同一套。頁首也要一起淡入（試過頁首直接顯示，使用者覺得原本的比較好）。節奏偏緊湊：每個元素間隔 50 ms、第一屏總長上限 0.45 秒、每個淡入 0.6 秒。

## 網站上會用到的基本資料

- 陳尚潁 Shang-Ying Chen，國立成功大學資源工程學系助理教授（2026/8 起）
- 研究室：地下資源與智慧計算研究室 Subsurface Resources and Intelligent Computing Laboratory
- 研究領域：地下資源工程數值模擬，包括地下水、地熱、碳封存、地下儲氣／儲氫、隧道、放射性廢棄物處置，涵蓋流體、熱傳與力學。專長是不確定性量化、資料同化、物理資訊神經網路（PINN）。
- 聯絡：shangying@gs.ncku.edu.tw｜資源新館四樓 43408｜06-2757575 ext. 62835
- Google Scholar `Kh6UKMAAAAAJ`｜ORCID 0000-0003-3036-0798｜ResearchGate `Shang-Ying-Chen`｜LinkedIn `shang-ying-chen-5b34351b9`
- 學歷與經歷：
  - 成大資源工程博士（2022/6）
  - 成大資源工程博士後（2022/8–2026/1）
  - Stanford Energy Science & Engineering 訪問博士後（2024/7–2025/7）
  - Stanford SUETRI-D 訪問研究員（2024/10–2025/4）
  - NSF/GEO 提案評審（2025）
  - 臺南大學綠色能源科技學系助理教授（2026/2–7）

## 待辦／先前的建議（使用者尚未決定）

2026-12 通盤檢視時提出過以下幾點，使用者決定先不動：

- 手機看 Google Sites 時，嵌入框只有約 450–490 px 高、要在框內捲動（Google Sites 依寬度等比例縮放嵌入框）；可考慮手機版加「開啟完整頁面 ↗」按鈕。
- RESEARCH 頁目前嵌的是資源工程概論簡報，不是研究介紹；可另做符合全站風格的研究頁。
- HOME「經歷」沒列成大博士後（2022–2026）；NEWS 沒有 2026/8 到任成大、2026/2 到任臺南大學兩則。
- NEWS 論文、演講各則的欄位寫法不一致；CV 的 CO2 未用下標、Stanford 所在地寫成 Palo Alto、缺教學段落。
- MEMBERS：王永凱沒有照片；「115-1 教師交辦事項」放在擔任助教下。
- 新增「加入我們／Prospective Students」招生區塊、Teaching 頁（2026-11 提過）。
