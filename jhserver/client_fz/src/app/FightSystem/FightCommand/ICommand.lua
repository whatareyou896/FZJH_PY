local interface = require("third.class.interface")

local ICommand = {}

function ICommand:runCommand()
end

return interface("ICommand", ICommand)
