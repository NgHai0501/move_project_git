# Context - Git Migration Tool

> **Mục đích**: Tài liệu context để debug nhanh khi có lỗi (Rule #3)
> **Cập nhật cuối**: Sprint 7 — 2026-03-01

---

## Kiến trúc

```
Frontend (HTML/CSS/JS) → FastAPI (Python) → Git APIs (GitLab v4, GitHub v3)
                                          → git clone/push --mirror (subprocess)
```

## Tech Stack
- **Backend**: FastAPI + uvicorn, httpx (async HTTP client)
- **Frontend**: Vanilla HTML/CSS/JS (không framework)
- **Auth**: Basic Auth (HTTPBasic) → `.env` chỉ chứa `BASIC_AUTH_USER`, `BASIC_AUTH_PASS`
- **Deploy**: Docker + docker-compose

## Quan trọng: Token đi qua UI, không qua .env
- Sprint 2: đã xóa source/dest config khỏi `.env`
- Token được nhập trên UI → gửi qua query params mỗi API call
- URL + type lưu `sessionStorage` (mất khi đóng tab), token KHÔNG lưu

## Migration Flow (Sprint 2)
1. **Clone mirror** từ source (trước khi tạo project ở dest)
2. **Check exists** ở destination
3. Nếu tồn tại → popup conflict → user chọn ghi đè/bỏ qua
4. **Tạo project** ở destination
5. **Push mirror** lên destination
6. Nếu push fail → **tự xóa project trống** ở dest + log warning
7. Cleanup temp dir

## URL Fix (Docker) — Sprint 2 + Sprint 3
- **Root cause**: `http_url_to_repo` từ GitLab API trả về URL container ID nội bộ (`http://b32cc337a03f/...`)
- **Fix Sprint 2**: Push dùng `build_clone_url()` (URL user nhập)
- **Fix Sprint 3**: Clone cũng dùng `build_clone_url()` — Sprint 2 chỉ fix push, quên fix clone

## Scope Check
- Dùng `SCOPE_HIERARCHY` map để nhận parent scopes
- GitLab: `api` → covers `read_api`, `read_repository`, `write_repository`
- GitHub: `admin:org` → covers `write:org`, `read:org`; `repo` → covers sub-scopes

## Undo
- Chỉ undo session hiện tại (không undo migration cũ)
- `_migrated_projects` list lưu info project đã migrate thành công
- Undo all: xóa tất cả, undo single: xóa 1 project
- Popup xác nhận trước khi xóa

## Snapshot Undo Overwrite (Sprint 5)
- Trước overwrite: clone mirror project cũ → `/tmp/snapshots/{id}/`
- Undo overwrite: xóa bản mới → tạo lại project → push snapshot → cleanup
- Snapshot chỉ tồn tại trong session (restart server → mất)

## Bulk Delete (Sprint 5)
- Nút "🗑️ Xóa đã chọn" hiện khi có ≥ 1 project tích ở source
- Confirm → xóa từng project → reload

## Delete Group/Project (Sprint 4)
- Xóa project + group ở cả source và dest
- Group rỗng → xóa trực tiếp. Group không rỗng → hỏi user có muốn force delete không
- Nút 🗑️ hiển khi hover, ghi log

## Conflict Dialog Fix (Sprint 4)
- Backend: reset `has_conflicts=False` ngay khi resolve
- Frontend: `conflictShownFor` Set chỉ show 1 lần/project

## API Structure
```
GET  /api/source/check?source_type=&source_url=&source_token=
GET  /api/source/groups?...
GET  /api/source/groups/{id}/projects?...
GET  /api/source/stats?...
DELETE /api/source/projects/{id}?...
DELETE /api/source/groups/{id}?...&force=true|false

GET  /api/dest/check?dest_type=&dest_url=&dest_token=
GET  /api/dest/groups?...
POST /api/dest/groups?...
GET  /api/dest/groups/{id}/projects?...
GET  /api/dest/stats?...
DELETE /api/dest/projects/{id}?...
DELETE /api/dest/groups/{id}?...&force=true|false

POST /api/migration/start
GET  /api/migration/status
POST /api/migration/resolve-conflict
GET  /api/migration/logs
GET  /api/migration/migrated
POST /api/migration/undo-all
POST /api/migration/undo/{project_id}
```

## Known Issues (đã fix Sprint 2)
1. ~~Token scope check quá strict~~ → SCOPE_HIERARCHY
2. ~~Push fail → project trống~~ → cleanup + flow mới
3. ~~Project trống không hiện~~ → bỏ `with_shared: false`
4. ~~Token trong .env~~ → nhập trên UI
5. ~~URL container ID~~ → `build_clone_url()`

## Cấu trúc file
```
app/
├── config.py          # Chỉ Basic Auth
├── auth.py           # HTTPBasic middleware
├── models.py         # Pydantic models
├── main.py           # FastAPI entry point
├── routers/
│   ├── source.py     # Source API + stats
│   ├── destination.py # Dest API + stats
│   └── migration.py  # Migration + undo
├── services/
│   ├── gitlab_service.py  # SCOPE_HIERARCHY, build_clone_url, get_stats
│   ├── github_service.py  # SCOPE_HIERARCHY, build_clone_url, get_stats
│   ├── git_service.py     # clone/push mirror
│   └── migration_service.py # Flow mới, undo, cleanup
└── static/
    ├── index.html     # Stats, undo actions, load all
    ├── css/style.css  # Sprint 2 styles
    └── js/
        ├── app.js     # sessionStorage, undo, stats, loadAll
        ├── api.js     # API wrapper + new endpoints
        └── ui.js      # Undo buttons, group count, stats
```
