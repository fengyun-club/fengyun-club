## 改了什么

<!-- 一句话说清这个 PR 做的事 -->

## 为什么改

<!-- 解决了什么问题 / 谁提的需求 / 对应哪个 issue -->

## 怎么验证的

- [ ] `cd backend && python manage.py test` 全过（当前 38 个用例）
- [ ] `cd frontend && npm run build` 构建通过
- [ ] 手动点过的页面：

## 自查清单

- [ ] 改了 `models.py` 时一并提交了迁移文件
- [ ] 没有提交 `.env`、`db.sqlite3`、`media/`、`node_modules`、`dist`
- [ ] 涉及权限 / 库存 / 积分 / 报名的改动，自己复核过扣减与重复提交