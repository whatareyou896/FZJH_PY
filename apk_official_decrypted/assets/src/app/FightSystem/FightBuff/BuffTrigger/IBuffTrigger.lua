local interface = require("third.class.interface")

local IBuffTrigger = {}

function IBuffTrigger:trigger()
end

return interface("IBuffTrigger", IBuffTrigger)
