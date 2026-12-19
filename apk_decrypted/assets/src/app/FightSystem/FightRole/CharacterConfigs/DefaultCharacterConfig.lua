return {
    systemMap = {
        --@desc 装备系统
        equipSystem = "app.FightSystem.FightRole.CharacterEquipment.CharacterEquipmentSystem",
        --@desc 角色属性系统
        attrSystem = "app.FightSystem.FightRole.CharacterAttr.PlayerAttr",
        --@desc 武学技能系统
        skillSystem = "app.FightSystem.FightRole.CharacterSkillSystem.PlayerSkillSystem",
        --@desc 拳脚系统
        fistFootSystem = "app.FightSystem.FightRole.FistFoot.CharacterFistFootSystem",
        --@desc 体力恢复功能
        tiliUpdateFunc = "app.FightSystem.FightRole.TiliRecoverSystem.TiliRecoverFunc",
        --@desc 武器切换功能
        switchWeaponFunc = "app.FightSystem.FightRole.CharacterEquipment.SwitchWeaponFunc",
        --@desc 护盾系统
        shieldSystem = "app.FightSystem.FightRole.CharacterShield.ShieldSystem",
        --@desc 待机动画管理系统
        idleStateAnimSystem = "app.FightSystem.FightRole.AnimSystem.IdleStateAnimSystem",
        --@desc 角色受击动画管理系统
        hurtStateAnimSystem = "src.app.FightSystem.FightRole.AnimSystem.HurtStateAnimSystem",
        --@desc 脚部动画系统
        bottomOfFootAnimSystem = "app.FightSystem.FightRole.AnimSystem.BottomOfFootAnimSystem",
        --@desc 头部文本系统
        topOfHeadTextSystem = "app.FightSystem.FightRole.AnimSystem.TopOfHeadTextSystem",
        --@desc 角色图标系统
        iconSystem = "app.FightSystem.FightRole.IconSystem.IconSystem",
        --@desc 气血恢复系统
        recoverQiFunc = "app.FightSystem.FightRole.CharacterRecovery.RecoverQiFunc",
        --@desc 易武系统
        changeWeaponFunc = "app.FightSystem.FightRole.CharacterEquipment.ChangeWeaponFunc",
        --@desc 逃跑功能
        runawayFunc = "app.FightSystem.FightRole.CharacterRunaway.RunawayFunc",
        --@desc 角色战斗状态管理
        characterBattleStateSystem = "app.FightSystem.FightRole.CharacterBattleState.CharacterBattleStateSystem",
        --@desc buff系统
        characterBuffSystem = "app.FightSystem.FightRole.CharacterBuff.BasicBuffSystem",
        --@desc 禁用操作系统
        banOperationSystem = "app.FightSystem.FightRole.CharacterOperationFunc.BanOperationSystem",
        --@desc 角色武学抗性系统
        skillResistanceSystem = "app.FightSystem.FightRole.CharacterSkillResistanceSystem.CharacterSkillResistanceSystem",
    }
}
