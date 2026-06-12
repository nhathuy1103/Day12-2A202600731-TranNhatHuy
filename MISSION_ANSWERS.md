# Day 12 Lab - Mission Answers

## Part 1: Localhost vs Production

### Exercise 1.1: Phát hiện anti-patterns

Các vấn đề trong `01-localhost-vs-production/develop/app.py`:

1. Hardcode `OPENAI_API_KEY` trong source code, dễ làm lộ khóa khi push lên GitHub.
2. Hardcode `DATABASE_URL`, bao gồm cả username và password của database.
3. In API key ra terminal bằng `print()`, khiến secret xuất hiện trong logs.
4. Không quản lý config bằng environment variables; `DEBUG` và `MAX_TOKENS` được ghi cố định.
5. Không có endpoint `/health`, nên cloud platform không biết process còn hoạt động hay không.
6. Không có endpoint `/ready`, nên load balancer không biết ứng dụng đã sẵn sàng nhận traffic chưa.
7. Bind vào `localhost`, khiến ứng dụng không nhận được kết nối từ bên ngoài container.
8. Port `8000` được hardcode thay vì đọc biến `PORT` do Railway hoặc Render cung cấp.
9. Luôn bật `reload=True`, không phù hợp với production và có thể tạo thêm process.
10. Không xử lý SIGTERM hoặc đóng tài nguyên theo graceful shutdown.
11. Dùng `print()` thay vì structured logging, khó tìm kiếm và phân tích logs.
12. Endpoint `/ask` không kiểm tra câu hỏi rỗng và không có xử lý lỗi rõ ràng.

### Exercise 1.2: Chạy basic version

Basic version có thể chạy và trả lời câu hỏi qua `POST /ask`, nhưng **không production-ready**. Ứng dụng chỉ phù hợp để demo trên máy cá nhân vì có secret hardcode, bind `localhost`, port cố định, bật reload, không có health check và không xử lý shutdown an toàn.

Lưu ý: endpoint basic nhận `question` dưới dạng query parameter:

```powershell
curl.exe -X POST "http://localhost:8000/ask?question=Hello"
```

### Exercise 1.3: So sánh basic và advanced

| Feature | Basic | Advanced | Tại sao quan trọng? |
|---|---|---|---|
| Config | Hardcode trong `app.py` | Đọc từ environment variables qua `config.py` | Có thể đổi config giữa local, staging và production mà không sửa code |
| Secrets | Hardcode và còn bị in ra logs | Đọc từ env, không log secret | Tránh lộ API key và thông tin database |
| Host | `localhost` | `0.0.0.0` từ config | Cho phép ứng dụng nhận traffic bên ngoài container |
| Port | Cố định `8000` | Đọc từ biến `PORT` | Hoạt động trên Railway, Render và các nền tảng cloud |
| Debug/reload | Luôn bật `reload=True` | Chỉ bật khi `DEBUG=true` | Tránh thêm process và hành vi không ổn định trong production |
| Health check | Không có | Có `GET /health` | Platform có thể theo dõi và restart ứng dụng khi cần |
| Readiness check | Không có | Có `GET /ready`, trả 503 khi chưa sẵn sàng | Load balancer chỉ gửi traffic khi ứng dụng đã sẵn sàng |
| Logging | Dùng `print()` và log secret | Structured JSON logging, không log secret | Logs dễ tìm kiếm, phân tích và gửi vào hệ thống giám sát |
| Input validation | Không kiểm tra câu hỏi rỗng | Trả HTTP 422 nếu thiếu câu hỏi | Client nhận lỗi rõ ràng và tránh xử lý dữ liệu không hợp lệ |
| Shutdown | Tắt đột ngột | Lifespan cleanup và xử lý SIGTERM | Hoàn thành request hiện tại và đóng tài nguyên an toàn |
| CORS | Không cấu hình | Origins được cấu hình bằng env | Kiểm soát frontend nào được phép gọi API |

### Checkpoint 1

- [x] Hiểu hardcode secret nguy hiểm vì secret có thể xuất hiện trong Git history và logs.
- [x] Biết dùng environment variables và module config tập trung.
- [x] Hiểu `/health` dùng cho liveness, `/ready` dùng để điều phối traffic.
- [x] Biết graceful shutdown giúp hoàn thành request và cleanup trước khi process dừng.

## Part 2: Docker

### Exercise 2.1: Dockerfile questions

1. Basic base image: `python:3.11`.
2. Working directory: `/app`.
3. Requirements are copied first so Docker can reuse the dependency cache.
4. `CMD` supplies an overridable default command; `ENTRYPOINT` defines the main executable.

### Exercise 2.3: Multi-stage build

- Builder stage installs dependencies and build tools.
- Runtime stage copies only runtime dependencies and application code.
- The final image is smaller because compilers and temporary build files are excluded.

Kết quả build và so sánh image:

| Image | Kích thước |
|---|---:|
| `my-agent:develop` | 1.66 GB |
| `my-agent:advanced` | 236 MB |

Image advanced nhỏ hơn khoảng **85.8%** so với image develop và đạt yêu cầu dưới `500 MB`.

### Exercise 2.2: Build and run results

- `docker build -f 02-docker/develop/Dockerfile -t my-agent:develop .`: thành công.
- `docker build -f 02-docker/production/Dockerfile -t my-agent:advanced .`: thành công.
- Container advanced trả HTTP 200 tại `/health`.
- Final project image `06-lab-complete-agent:latest` có kích thước khoảng `249 MB`.

### Exercise 2.4: Architecture

```text
Client -> Nginx -> Agent instances -> Redis
```

Docker Compose khởi động Nginx, agent và Redis. Client chỉ gọi Nginx; Nginx
reverse-proxy và phân phối request tới các agent; các agent dùng Redis làm
shared storage để mọi replica cùng đọc được history, rate window và budget.

### Checkpoint 2

- [x] Hiểu cấu trúc Dockerfile
- [x] Biết lợi ích của multi-stage builds
- [x] Hiểu Docker Compose orchestration
- [x] Biết cách debug container bằng `docker logs` và `docker exec`

## Part 3: Cloud Deployment

### Exercise 3.1: Railway deployment

- URL: https://aihotrotimquanan-production.up.railway.app
- Final secured application deployment status: `SUCCESS`.
- Verified `/health` and `/ready` returned HTTP 200 on June 12, 2026.
- Verified `/ready` reports Redis storage.
- Verified `/ask` without API key returned HTTP 401.
- Verified requests with a valid API key succeed.
- Verified request 11 from one user within a minute returned HTTP 429.
- Railway healthcheck succeeded during deployment.

### Checkpoint 3

- [x] Deploy thành công lên ít nhất 1 platform
- [x] Có public URL hoạt động
- [x] Hiểu cách set environment variables trên cloud
- [x] Biết cách xem logs

### Exercise 3.2: Railway vs Render

`railway.toml` cấu hình cách Railway build, healthcheck, restart và deploy cho
service đã liên kết. `render.yaml` là Blueprint khai báo đầy đủ service, runtime,
build/start commands và environment variables để Render tạo hạ tầng từ GitHub.

## Part 4: API Security

### Exercises 4.1-4.4

- API key is read from `AGENT_API_KEY` and checked using `X-API-Key`.
- Missing or invalid keys return HTTP 401.
- Keys can be rotated by changing the environment variable and redeploying.
- Rate limiting uses a Redis sorted-set sliding window with 10 requests/minute/user.
- Cost guard tracks each user's monthly spend in Redis and returns HTTP 402 above 10 USD.

Kết quả kiểm thử final project:

| Test | Kết quả |
|---|---|
| Gọi `/ask` không có `X-API-Key` | HTTP 401 |
| Gọi `/ask` với API key hợp lệ | HTTP 200 |
| Gửi dữ liệu không hợp lệ | HTTP 422 |
| Request 1 đến 10 trong một phút | HTTP 200 |
| Request thứ 11 trong một phút | HTTP 429 |
| Vượt monthly budget trong automated test | HTTP 402 |

JWT flow của bản production: client gửi username/password tới `/token`, server xác thực và ký JWT; client gửi token bằng `Authorization: Bearer <token>`; dependency xác minh chữ ký, hạn dùng và danh tính trước khi cho phép gọi endpoint.

Bản production dùng sliding-window theo từng user. User thường có giới hạn 10
requests/phút; admin không bypass hoàn toàn mà dùng tier cao hơn là 100
requests/phút. Final project dùng Redis sorted set để rate limit vẫn chính xác
khi chạy nhiều replica.

### Checkpoint 4

- [x] Implement API key authentication
- [x] Hiểu JWT flow
- [x] Implement rate limiting
- [x] Implement cost guard với Redis

## Part 5: Scaling and Reliability

### Exercises 5.1-5.5

- `/health` is the liveness endpoint.
- `/ready` checks application readiness and optionally requires Redis.
- Uvicorn receives SIGTERM and completes shutdown through the FastAPI lifespan handler.
- Conversation history, rate windows, and budget usage are stored in Redis.
- Nginx load-balances scaled agent containers started with `docker compose up --scale agent=3`.

Kết quả kiểm thử:

- `/health`: HTTP 200.
- `/ready`: HTTP 200 và báo storage là Redis.
- Chạy thành công 3 agent replicas sau Nginx.
- Requests được phục vụ bởi 3 container ID khác nhau.
- Conversation history vẫn dùng chung qua Redis; sau 9 lượt hỏi có 18 messages.
- Gửi SIGTERM cho một agent tạo log `graceful_shutdown`; container thoát với exit code `0`.
- `python check_production_ready.py`: `11/11 checks passed`.
- `python -m pytest tests -q`: `4 passed`.

### Checkpoint 5

- [x] Implement health và readiness checks
- [x] Implement graceful shutdown
- [x] Refactor code thành stateless
- [x] Hiểu load balancing với Nginx
- [x] Test stateless design
