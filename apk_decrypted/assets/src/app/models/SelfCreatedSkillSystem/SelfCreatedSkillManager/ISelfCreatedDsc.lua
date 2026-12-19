local interface = require("third.class.interface")

local ISelfCreatedDsc = {}

function ISelfCreatedDsc:getSkillDsc()
end

function ISelfCreatedDsc:getCreatingSkillDsc()
end

function ISelfCreatedDsc:getCreatedSkillDsc()
end

function ISelfCreatedDsc:getAttackLevel()
end

function ISelfCreatedDsc:getHitLevel()
end

function ISelfCreatedDsc:getDefenseLevel()
end

function ISelfCreatedDsc:getParryLevel()
end

function ISelfCreatedDsc:getAttackSpeedLevel()
end

function ISelfCreatedDsc:getDodgeLevel()
end

function ISelfCreatedDsc:getBloodLevel()
end

function ISelfCreatedDsc:getRecoveryLevel()
end

return interface("ISelfCreatedDsc", ISelfCreatedDsc)