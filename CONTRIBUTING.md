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

## 八、怎么参与（无需申请权限）

仓库是公开的，**不用等管理员加你**。任何人按下面三步就能贡献代码，改动只在你自己的副本里，不会碰到官方仓库。

```bash
# 1. 先把官方仓库复制到自己账号下（GitHub 网页点右上角 Fork 也行）
git clone https://github.com/fengyun-club/fengyun-club.git
cd fengyun-club

# 2. 建自己的分支，改完推到你 fork 出来的仓库
git switch -c feat/gear-stocktake
# …改代码…
git add -A
git commit -m "feat: 装备盘点支持导出差异表"
git push origin feat/gear-stocktake

# 3. 到 GitHub 上点 Compare & pull request，把改动提回官方仓库
```

提 PR 之后由维护者评审合并。你也可以随时 `git remote add upstream https://github.com/fengyun-club/fengyun-club.git`，用 `git fetch upstream` 跟上官方最新代码。

需要长期维护、想直接开分支的同学，再找社长要 write 权限即可；fork 路线对一次性的小改动完全够用。

**发起协作时只需把仓库链接发到群里**：<https://github.com/fengyun-club/fengyun-club>。对方点开、Fork、改、提 PR 即可，不需要社长逐个邀请（GitHub 的私有仓库没有"邀请链接"这种东西，公开仓库才是真正的零审批）。

---

## 九、发布

打 tag 与 `main` 同步，格式 `v1.2.0`。部署机拉 `main` 后按 README 的"生产部署"执行，先 `migrate` 再重启服务，出问题回退到上一个 tag。

---

## 十、仓库地址

官方仓库：<https://github.com/fengyun-club/fengyun-club>（公开）

本机已装好 git，推送走配置好的代理即可，无需再设置。若换一台机器，装完 git 后执行：

```powershell
git config --global http.https://github.com.proxy http://127.0.0.1:7897
```

网络不通时先确认本机代理软件已启动，端口按实际修改。