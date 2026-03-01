# Hướng dẫn cài đặt - Git Migration Tool

## Yêu cầu
- Docker & Docker Compose
- Git
- Personal Access Token cho Source và Destination

## Bước 1: Clone project
```bash
git clone <repo_url>
cd move_project_git
```

## Bước 2: Tạo file .env
```bash
cp .env.example .env
```

Mở file `.env` và điền thông tin:

```env
# Source
SOURCE_TYPE=gitlab          # hoặc github
SOURCE_URL=https://gitlab.com
SOURCE_TOKEN=glpat-xxxx

# Destination
DEST_TYPE=github            # hoặc gitlab
DEST_URL=https://github.com
DEST_TOKEN=ghp_xxxx

# Đăng nhập web
BASIC_AUTH_USER=admin
BASIC_AUTH_PASS=your_password
```

## Bước 3: Tạo Personal Access Token

### GitLab Token
1. Vào GitLab → Settings → Access Tokens
2. **Source** cần scope: `read_api`, `read_repository`
3. **Destination** cần scope: `api`

### GitHub Token
1. Vào GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. **Source** cần scope: `repo`, `read:org`
3. **Destination** cần scope: `repo`, `admin:org`

## Bước 4: Chạy với Docker
```bash
docker-compose up --build
```

Ứng dụng chạy tại: **http://localhost:8000**

## Bước 5: Đăng nhập
- Username: giá trị `BASIC_AUTH_USER` trong `.env`
- Password: giá trị `BASIC_AUTH_PASS` trong `.env`

## Chạy không dùng Docker (development)
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
