local interface = require("third.class.interface")

local ICharacterFcatory = {}

--@desc: 角色创建
--@author:Seven
--@time:2021-07-26 16:35:35
--@return [src.app.FightSystem.FightRole.FightCharacter#FightCharacter]
function ICharacterFcatory:getCharacter()
end

return interface("ICharacterFcatory", ICharacterFcatory)
