# 协作指南

面向一起维护这套系统的社员。目标是：多人同时改也不互相踩，随时能回滚，随时能交给下一届。

---

## 一、本地环境

```bash
# 后端
cd backend
python -m venv ../.venv
../.venv/Scripts/activate        # Windows；macOS/Linux 用 source ../.venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env
python manage.py migrate
python manage.py seed_demo       # 可选，灌演示数据
python manage.py runserver 127.0.0.1:8010

# 前端（另开一个终端）
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

改完代码，提交前至少跑一遍：

```bash
cd backend && python manage.py test      # 当前 38 个用例
cd frontend && npm run build             # 构建能过才算改完
```

---

## 二、分支约定

| 分支 | 用途 | 谁能推 |
| --- | --- | --- |
| `main` | 随时可部署的稳定版本 | 只接受 PR 合并，不直接推 |
| `feat/简述` | 新功能，如 `feat/gear-stocktake` | 各人自己 |
| `fix/简述` | 修 bug，如 `fix/checkin-duplicate` | 各人自己 |
| `docs/简述` | 文档、注释 | 各人自己 |

一个分支只做一件事。别把"改样式 + 加接口 + 升依赖"塞进同一个 PR，评审时没人看得懂。

合并后删掉远端分支，保持列表干净。

---

## 三、提交信息

格式：`类型: 说明`，说明用中文写清楚"做了什么"，不写"update""修改"。

```
feat: 装备借还支持批量归还
fix: 签到并发重复加积分
docs: 补充部署申请的服务器配置
style: 统一后台表格间距
refactor: 抽出图片上传校验
```

一次提交对应一个可回滚的完整改动。提交前 `git diff` 看一遍，别把调试用的 `console.log`、临时截图、`db.sqlite3` 带进去。

---

## 四、PR 与评审

1. 开 PR 前先把 `main` 合进自己的分支，解决冲突后再提。
2. PR 描述写三行：改了什么、为什么改、怎么验证的（跑了哪些测试/点了哪些页面）。
3. 至少一位同学 review 后合并。涉及权限、库存、积分、报名逻辑的改动，必须两个人看过。
4. 评审重点看：权限有没有漏判、库存/积分会不会重复扣加、迁移文件是否完整、前端有没有把 401 处理掉。

### 冲突高发文件

`backend/fengyun/settings.py`、`backend/fengyun/urls.py`、`frontend/src/styles.css`、`frontend/src/App.jsx`。

改这些之前先在群里说一声；`styles.css` 按模块追加到文件末尾并加注释分隔，别在中间插。

---

## 五、数据库迁移

- 改完 `models.py` 必须自己生成迁移并一起提交：`python manage.py makemigrations accounts activities gear content`。
- 两个人同时生成了迁移，会出现两个 `0002_xxx`，合并时保留两个文件、把 `dependencies` 串起来，不要删别人的。
- 迁移文件一旦合进 `main` 就不要再改，改错就新增一个迁移修。

---

## 六、不要提交的东西

`.env`、任何真实社员数据（学号、手机号、身份证）、`db.sqlite3`、`media/` 下的真实照片、`node_modules`、`dist`。

`.gitignore` 已经覆盖这些；如果你发现 `git status` 里出现了它们，先停下来检查，不要 `git add -f`。

演示账号密码 `Fengyun@2026` 写在 `seed_demo` 里，只能用于本地演示，生产环境不要执行种子命令。

---

## 七、发布

打 tag 与 `main` 同步，格式 `v1.2.0`。部署机拉 `main` 后按 README 的"生产部署"执行，先 `migrate` 再重启服务，出问题回退到上一个 tag。

---

## 八、首次上传到 GitHub

本机目前**没有安装 git**，两条路选一条。

### 路线 A：装了 git（推荐，后续协作都靠它）

```powershell
winget install --id Git.Git -e
# 装完重开终端
cd fengyun-club
git init -b main
git add .
git commit -m "chore: 初始化峰云社社务管理系统"
git remote add origin https://github.com/<你的账号>/fengyun-club.git
git push -u origin main
```

推之前先 `git status` 确认没有 `.env`、`db.sqlite3`、`media/`、`node_modules`。

### 路线 B：不装 git，用网页上传

GitHub 仓库页 → Add file → Upload files → 把 `backend`、`frontend/src`、`deploy`、`.env.example`、`.gitignore`、`README.md` 拖进去。

注意：网页上传会漏掉以 `.` 开头的文件，`.env.example`、`.gitignore` 要单独确认是否上传成功；也不要拖 `node_modules` 和 `dist`，体积会爆。

后续多人协作还是得装 git，路线 B 只适合先占个仓库。