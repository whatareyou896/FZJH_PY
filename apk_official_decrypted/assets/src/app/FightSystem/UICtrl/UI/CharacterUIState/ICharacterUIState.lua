local interface = require("third.class.interface")

local ICharacterUIState = {}

function ICharacterUIState:onInit()
end

function ICharacterUIState:onEnter(params)
end

function ICharacterUIState:onLeave()
end

function ICharacterUIState:onUpdate(ft)
end

return interface("ICharacterUIState", ICharacterUIState)
