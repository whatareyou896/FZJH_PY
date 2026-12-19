local interface = require("third.class.interface")

local IEffectTrigger = {}

function IEffectTrigger:trigger()
end

return interface("IEffectTrigger", IEffectTrigger)
