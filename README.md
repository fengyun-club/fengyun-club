# 中国农业大学峰云社 · 社务管理系统

面向峰云社（户外运动社团）的「官网展示 + 社务管理」一体化系统。前台承担招新、活动发布、
社庆专题与相册展示；后台管理活动报名、装备借还、社员档案、冬训打卡与入社审批。

技术架构参考中国农业大学互联网协会综合管理系统（Django + React 前后端分离、
统一目录、nginx + systemd 部署），**业务模块按户外社团的实际运作重新设计**，
未沿用「竞赛 / 作品 / 荣誉」那套结构。

> **使用前请先读 [NOTICE.md](NOTICE.md)**：校徽等标识素材版权归中国农业大学，仅限校内非商业用途；
> 仓库不含任何真实社员数据；演示口令 `Fengyun@2026` 不得用于正式部署。

**成果展示页（无需登录，公开可看）**：<https://fengyun-club.github.io/fengyun-club/>

---

## 一、技术栈

| 层 | 选型 |
| --- | --- |
| 后端 | Python 3.13 / Django 5.2 / Django REST Framework |
| 认证 | SimpleJWT + 自绘图形验证码（Pillow，缓存 5 分钟） |
| 数据库 | SQLite（开发）/ PostgreSQL（生产），`.env` 切换 |
| 前端 | React 18 / Vite 5 / Ant Design 5 |
| 导出 | openpyxl（社员名单、活动报名、装备借还、报名汇总） |
| 部署 | Gunicorn + Nginx + systemd |

主题色 `#00873C`（农大绿），校徽与 favicon 取自中国农业大学官方标识，
响应式适配 PC / 平板 / 手机。

---

## 二、目录结构

```
fengyun-club/
├── backend/                 # Django 后端
│   ├── accounts/            # 社员、部门、入社申请、验证码登录
│   ├── activities/          # 线路库、活动、报名、训练打卡
│   ├── gear/                # 装备台账、借还记录
│   ├── content/             # 文章、相册、社庆祝福、站点概览
│   ├── fengyun/             # settings / urls / 权限 / 分页 / Excel / 上传 / 通知
│   ├── scripts/smoke_test.py
│   ├── manage.py
│   └── requirements.txt
├── frontend/                # React 前端
│   ├── public/cau-logo.png  # 校徽
│   └── src/
│       ├── pages/           # 首页、简介、活动、新闻、相册、社庆、入社、登录、个人中心
│       ├── admin/           # 数据看板、活动、装备、社员、审批、内容
│       ├── components/      # 站点框架、卡片、页头横幅、图片上传
│       ├── context/         # 登录态
│       └── api/client.js
├── deploy/
│   ├── nginx.conf
│   ├── fengyun.service
│   ├── fengyun-overdue.service
│   └── fengyun-overdue.timer
├── .env.example
└── README.md
```

---

## 三、功能清单

### 前台（访客 / 社员）

1. **首页**：社团定位、实时统计、下一场活动卡片、社庆倒计时、新闻列表
2. **社团简介**：社团档案、五个部门职责、大事记时间轴
3. **活动与线路**：按类型筛选、关键词搜索、分页；详情页展示难度、风险等级、里程/爬升/海拔、
   装备要求、风险提示、报名进度
4. **活动报名**：填写紧急联系人与电话、勾选免责声明；名额满自动进入候补队列；
   可取消，取消后候补首位自动转正
5. **新闻公告**：五个栏目（新闻/通知/回顾/安全/社庆）、置顶、阅读量
6. **活动相册**：相册封面 + 灯箱预览
7. **社庆专题**：倒计时、兄弟社团祝福展示、在线提交祝福（含视频链接）
8. **加入我们**：在线入社申请，提交后进入管理员审批队列
9. **个人中心**：我的活动、我的装备借还（含超期标红）、训练记录录入

### 后台（干事 / 管理员）

0. **部门工作台**：登录后的首页。只显示你所在部门装的模块；顶部是各模块汇上来的待办
   （装备超期、入社待审、自建表待处理）；负责人可就地进「部门与模块」调整
0.5 **部门与模块**：模块市场（给部门装/关模块、设可见范围）+ 部门自建记录表
   （自己定字段、状态流、视图，不写代码），支持从模板一键建表、Excel 导出
1. **数据看板**：社员数、装备总数、在借单数、待审批数、装备使用率、部门人数、超期清单
2. **活动管理**：发布/编辑/删除活动，查看报名名单，审批报名、签到（自动加积分）、导出名单
3. **装备管理**：装备台账增改、借出登记（库存不足拦截）、归还入库、损坏赔付处理、明细导出
4. **社员管理**：按部门/角色/关键词筛选、新增社员、重置密码、Excel 导出
5. **入社审批**：查看申请详情，通过后自动创建账号并生成初始密码，拒绝留痕
6. **内容管理**：文章发布/编辑/删除、置顶、上下架

### 角色权限矩阵

| 能力 | 访客 | 社员 | 干事 | 管理员 |
| --- | :-: | :-: | :-: | :-: |
| 浏览前台内容 | ✓ | ✓ | ✓ | ✓ |
| 提交入社申请 / 社庆祝福 | ✓ | ✓ | ✓ | ✓ |
| 报名活动、查看个人记录 | — | ✓ | ✓ | ✓ |
| 录入训练记录 | — | ✓ | ✓ | ✓ |
| 活动/装备/内容维护 | — | — | ✓ | ✓ |
| 报名审批、签到、导出 | — | — | ✓ | ✓ |
| 社员账号管理、入社审批、重置密码 | — | — | — | ✓ |
| 给本部门装/关模块、建部门自建表 | — | — | ✓ | ✓ |
| 别的部门装的模块 | — | — | — | ✓ |

权限在后端逐个接口校验（`fengyun/permissions.py`、`modules/permissions.py`），不是前端隐藏按钮。

### 模块化（`backend/modules`）

功能不是写死在导航里的，而是"装"到部门上的：

| 概念 | 模型 | 说明 |
| --- | --- | --- |
| 模块 | `registry.MODULES` | 系统提供哪些能力，加一行就多一个可安装的模块 |
| 部门配置 | `DepartmentModule` | 哪个部门装了哪个模块、可见范围（本部门/全体/仅负责人）、部门参数 |
| 自建表 | `RecordSchema` | 部门自己配的表：字段（8 种类型）、状态流（≤5 步）、默认视图 |
| 记录 | `Record` | `JSONField` 存内容，状态按流程推进，导出自带 |

初始化：`python manage.py seed_modules --demo`（按部门名装默认模块，并生成两张示例表）。

---

## 四、本地启动

### 1. 后端

```bash
cd fengyun-club
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r backend/requirements.txt
copy .env.example .env        # Linux: cp .env.example .env

cd backend
python manage.py migrate
python manage.py seed_demo    # 写入演示数据（部门、社员、线路、活动、装备、文章）
python manage.py runserver 127.0.0.1:8010
```

演示账号（`seed_demo` 生成）：

| 账号 | 密码 | 角色 |
| --- | --- | --- |
| `admin` | `Fengyun@2026` | 管理员（社长） |
| `officer01` | `Fengyun@2026` | 部门干事 |
| `member01` | `Fengyun@2026` | 普通社员 |

正式环境请勿使用上述密码，用 `python manage.py createsuperuser` 或后台「新增社员」建号。

### 2. 前端

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173，已配置 /api 代理到 8010
```

生产构建：

```bash
npm run build      # 产物在 frontend/dist
```

---

## 怎么参与开发

仓库公开，不用申请权限：**Fork → 建分支 → 推送 → 提 PR**。完整流程与提交规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。

```bash
git clone https://github.com/fengyun-club/fengyun-club.git
cd fengyun-club
git switch -c feat/你的功能
# 改完
git commit -m "feat: 说明"
git push origin feat/你的功能
```

然后在 GitHub 上点 Compare & pull request，按模板填三行说明即可。`main` 分支有保护，只能通过 PR 合并。

---

## 五、环境变量（.env.example）

| 变量 | 说明 |
| --- | --- |
| `DJANGO_SECRET_KEY` | 生产必须替换为 50 位以上随机串 |
| `DJANGO_DEBUG` | 生产设为 `False` |
| `DJANGO_ALLOWED_HOSTS` | 逗号分隔的域名 |
| `DB_ENGINE` | `sqlite` 或 `postgres` |
| `DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT` | PostgreSQL 连接参数 |
| `CORS_ALLOWED_ORIGINS` | 开发环境前端地址 |
| `ANNIVERSARY_DATE` | 社庆日期，驱动首页与专题页倒计时 |
| `SITE_LOGIN_URL` | 通知邮件里给出的登录入口 |
| `EMAIL_BACKEND` | 开发用 `console`（邮件打在控制台），生产用 `smtp` |
| `EMAIL_HOST/EMAIL_PORT/EMAIL_HOST_USER/EMAIL_HOST_PASSWORD` | SMTP 账号，`EMAIL_USE_SSL` 默认为 465 端口 |
| `DEFAULT_FROM_EMAIL` | 发件人显示名 |
| `NOTIFY_WEBHOOK_URL` | 企业微信 / 钉钉群机器人地址，留空则不推送 |
| `OVERDUE_CHECK_HOUR` | 装备超期扫描时刻（配合 systemd timer） |

切换 PostgreSQL：把 `DB_ENGINE` 改为 `postgres`，填好连接信息，安装
`psycopg[binary]`，再执行 `migrate`。

---

## 六、测试

```bash
cd backend
python manage.py test
```

当前 59 个用例，覆盖：验证码与登录、角色越权拦截、入社申请去重与审批建号、
报名免责校验、满员转候补、取消后候补转正、重复报名拦截、签到加积分、Excel 导出、
装备借出扣减、超量拦截、归还回补、损坏赔付扣总库存；图片上传（格式伪造拦截、路径穿越拦截、
封面写回）、审批通过发账号邮件、装备超期扫描与邮件提醒；
模块化层（模块安装权限、跨部门隔离、字段类型与必填校验、状态流上限、记录越权与导出）。

另附端到端冒烟脚本：

```bash
# Windows PowerShell
Get-Content scripts\smoke_test.py -Raw | ..\.venv\Scripts\python.exe manage.py shell
```

---

## 七、生产部署

```bash
# 1. 上传代码到 /srv/fengyun
# 2. 后端
cd /srv/fengyun
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
cp .env.example .env && vim .env          # 改 SECRET_KEY、DEBUG=False、数据库
cd backend
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py collectstatic --noinput
../.venv/bin/python manage.py createsuperuser

# 3. 前端
cd /srv/fengyun/frontend && npm ci && npm run build

# 4. 服务
sudo cp deploy/fengyun.service /etc/systemd/system/
sudo mkdir -p /var/log/fengyun && sudo chown www-data:www-data /var/log/fengyun
sudo systemctl daemon-reload && sudo systemctl enable --now fengyun

# 5. Nginx
sudo cp deploy/nginx.conf /etc/nginx/conf.d/fengyun.conf
sudo nginx -t && sudo systemctl reload nginx
```

`nginx.conf` 已包含：HTTP 跳 HTTPS、SPA history 回退、`/api` 反代、`/static` 与 `/media` 直出、
构建产物长缓存、gzip。证书路径按实际域名替换。

> 注：`/api/media` 与 `/media` 需要在 `DJANGO_DEBUG=False` 时由 Nginx 提供，
> 开发环境 Django 会自动托管。

### 装备超期每日扫描

```bash
sudo cp deploy/fengyun-overdue.service deploy/fengyun-overdue.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fengyun-overdue.timer
sudo systemctl list-timers fengyun-overdue.timer   # 确认下次触发时间
```

手动执行与调试：

```bash
python manage.py check_overdue --dry-run   # 只列出超期清单，不写库不通知
python manage.py check_overdue --no-mail   # 只推群消息，不发邮件
python manage.py check_overdue             # 标记为「已超期」并发邮件 + 群汇总
```

---

## 八、图片上传与通知

### 图片上传

后台的文章封面、活动封面、装备照片统一走一个入口：

1. 前端 `ImageUploader` 组件把文件 `POST /api/upload/`（带 `kind` 区分目录）；
2. 后端校验扩展名、10MB 上限与**文件头真实类型**（改后缀的假图片会被 400 拦下），
   以随机文件名落到 `MEDIA_ROOT/<kind>/<年月>/`；
3. 返回 `{path, url}`，表单提交时只传相对路径，业务接口再用 `MediaPathField` 校验一次，
   含 `..` 或指向 MEDIA_ROOT 之外的路径直接拒绝。

读接口同时给出两个字段：`cover`（相对路径，供表单回填）与 `cover_url`（绝对地址，供 `<img>`）。
上传权限为干事及以上。

### 通知

| 场景 | 邮件 | 群机器人 |
| --- | :-: | :-: |
| 入社审批通过（附账号与初始密码） | ✓ 发给申请人 | ✓ |
| 收到新的入社申请 | — | ✓ 提醒管理员 |
| 活动候补转正 | ✓ 发给社员 | — |
| 装备超期（每日扫描） | ✓ 按人汇总 | ✓ 单日超期总览 |

发送实现都在 `backend/fengyun/notify.py`，任何通知失败只记日志，不影响主流程。
邮件地址为空、`NOTIFY_WEBHOOK_URL` 未配置时自动跳过，不会报错。

开发环境验收方式：`EMAIL_BACKEND` 保持默认的 console，跑一遍审批，终端会直接打印邮件全文。

---

## 九、接口一览（节选）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/auth/captcha/` | 获取图形验证码（返回 key + base64） |
| POST | `/api/auth/login/` | 登录，需 username/password/captcha_key/captcha_code |
| GET/PATCH | `/api/auth/me/` | 当前用户资料 |
| POST | `/api/auth/change-password/` | 修改密码 |
| POST | `/api/upload/` | 图片上传（干事以上），返回 path + url |
| GET | `/api/overview/` | 首页汇总（统计、近期活动、社庆倒计时） |
| GET | `/api/activities/` | 活动列表（category/status/keyword/upcoming） |
| POST | `/api/activities/{id}/signup/` | 报名（满员自动候补） |
| POST | `/api/activities/{id}/cancel-signup/` | 取消报名（候补首位自动转正并邮件通知） |
| POST | `/api/activities/{id}/checkin/{reg_id}/` | 签到（干事以上） |
| GET | `/api/activities/{id}/export/` | 导出报名名单 |
| POST | `/api/gear-loans/borrow/` | 装备借出（干事以上） |
| POST | `/api/gear-loans/{id}/give_back/` | 归还 / 损坏处理 |
| GET | `/api/members/export/` | 社员名单导出 |
| POST | `/api/applications/{id}/approve/` | 审批通过并建号（自动发账号邮件） |
| GET | `/api/workbench/` | 我的部门工作台（部门、已装模块、汇总待办） |
| GET | `/api/module-catalog/` | 模块市场清单 + 支持的字段类型 |
| GET/POST/PATCH/DELETE | `/api/dept-modules/` | 部门的模块开关与可见范围（部门负责人以上） |
| GET/POST/PATCH/DELETE | `/api/record-schemas/` | 部门自建表（部门负责人以上写） |
| GET | `/api/record-schemas/templates/` | 建表模板（赞助跟进/装备送修/值班表） |
| GET/POST/PATCH/DELETE | `/api/records/` | 自建表记录（按部门隔离，只能改自己建的） |
| POST | `/api/records/{id}/transition/` | 推进状态（须在流程内） |
| GET | `/api/records/export/?schema=` | 按表结构导出 Excel |

---

## 十、已知约束与后续

1. **相册照片**：`Photo.image` 已支持路径提交，但前台相册没有独立的管理页，
   批量上传需要从接口或后续补一个「相册管理」页面。
2. **通知仅为单向**：只发不收，没有回信解析与退订；如需短信，可替换 `notify.py` 的发送实现。
3. **Windows 构建注意**：若本机启用了应用控制策略，rollup 的原生二进制会被拦截，
   `package.json` 已通过 `overrides` 指向 `@rollup/wasm-node` 规避，无需额外操作。
4. **积分规则**：当前按活动 `points_reward` 在签到时累加，未做防重复（已签到状态拦截）。
5. **协作开发**：代码已托管在 GitHub（私有仓库），多人协作的分支约定、提交规范、
   迁移冲突处理和评审流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。