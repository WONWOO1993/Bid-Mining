# 비드마이닝(Bid-Mining)

키워드 기반 나라장터(G2B) 공고 수집 시스템.

## 📌 Project Overview
- **Version**: v1.0.0
- **Author**: SEO WONWOO
- **Contact**: winter0233@gmail.com
- **License**: MIT License

---

## 🛠 Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

## 🚀 Run

```powershell
.\.venv\Scripts\python -m g2b_info_system.app
```

## 🧪 Test

```powershell
.\.venv\Scripts\python -m pytest -q
```

## ⚙️ Required Settings

- Public data API service key for `조달청_나라장터 입찰공고정보서비스`
- SMTP settings if email sending is used

## 📦 Build Windows Executable

```powershell
.\.venv\Scripts\python -m PyInstaller --noconsole --name g2b-info-system src\g2b_info_system\app.py
```

The generated executable is under `dist\g2b-info-system`.

## 📝 Notes

- The app uses the official public data API, not G2B browser scraping.
- First-version supported business categories are 물품, 용역, 공사, 외자.
- Email sending requires a working SMTP account. Some providers require an app password.
- Settings are saved locally as JSON under the user's application data directory.

## 📅 Changelog

＊ v1.0.0 (2026-06-07)
- Initial Release (물품, 용역, 공사, 외자 카테고리 지원)
- 키워드 기반 자동 수집 및 이메일 발송 기능 구현