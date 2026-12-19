# 进度卡 · CORE-00H · pairs __pairs 热修

- agent: core　状态: 完成

## 做了什么
- 00_env.lua 重定义 pairs：rawget(t,"__pairs") → mt.__pairs → 原始 pairs。
- 根因：third.inherit 实例字段在 rawget(self,"__inherit").values，trimRoleData 依赖 pairs 走 __pairs。

## 怎么跑
- `D:/software/python/python pc_client/role_host.py` → 与基线逐字节一致，9/9 PASS。
- `D:/software/python/python pc_client/probes/storage/run.py` → RoleData 179 字段往返通过。

## 未决
- 无。注意：任何依赖 `pairs` 看到 inherit 实例数据的地方现在都按原版语义工作。
