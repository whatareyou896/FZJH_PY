# -*- coding: utf-8 -*-
"""官方日志 / 统计上报类接口（fire-and-forget）。

这些接口在官方 PHP 里只写日志表或统计表，应答固定 `{"errcode":0}`；
客户端不读 data。以前私服没有 handler，会落到宿主「宽容兜底」——
虽然客户端不崩，但审计里它们一直是“静默 errcode=0”的未覆盖缺口。

本模块只接管**确实没有业务状态**的上报：
  · upload_acquisition_log       物品获得日志
  · upload_client_error_message  客户端错误日志
  · upload_error_msg             客户端错误上报（Collection.lua）
  · upload_fzjh_stat             统计打点
  · upload_weapon_repair_log     武器修理日志
  · collect_spring_data          春节活动收集数据（Statistics.lua）

**不接管**（带业务状态，需要按实体存档实现）：
  · upload_fond_dream_role       梦境角色属性（errcode 2 回校验结果）
  · upload_abnormal_hangUp_task  异常挂机任务恢复
"""
NAME = 'official_logs'
TITLE = '官方日志/统计上报'
ENDPOINTS = [
    'upload_acquisition_log',
    'upload_client_error_message',
    'upload_error_msg',
    'upload_fzjh_stat',
    'upload_weapon_repair_log',
    'collect_spring_data',
]


def handle(ctx):
    ep = ctx.endpoint
    if ep not in ENDPOINTS:
        return None
    # 官方这些路由都只 insert 日志/统计后返回 success；单机没有运营后台，
    # 保留调用链与应答形状即可。日志落到宿主请求日志，便于排障。
    ctx.log('[官方上报] %s（body=%d B）'
            % (ep, len(getattr(ctx, 'body', b'') or b'')))
    return ctx.ok({}, '★ %s（官方只记日志，已确认收到）' % ep)
