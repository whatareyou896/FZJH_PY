local interface = require("third.class.interface")

local IActiveSkillReleaseCondition = {}

function IActiveSkillReleaseCondition:canRelease(f_character)
end

return interface("IActiveSkillReleaseCondition", IActiveSkillReleaseCondition)
