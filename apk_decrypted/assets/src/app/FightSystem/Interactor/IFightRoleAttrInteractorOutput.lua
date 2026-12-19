local interface = require("third.class.interface")

local IFightRoleAttrInteractorOutput = {}

function IFightRoleAttrInteractorOutput:onStartFight()
end

--@desc: 更新角色属性信息
--@author:Seven
--@time:2020-09-17 17:11:04
function IFightRoleAttrInteractorOutput:updateRoleAttrInfo()
end

return interface("IFightRoleAttrInteractorOutput", IFightRoleAttrInteractorOutput)
