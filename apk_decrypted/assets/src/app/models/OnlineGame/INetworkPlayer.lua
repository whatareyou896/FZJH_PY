local interface = require("third.class.interface")

local INetworkPlayer = {}

function INetworkPlayer:getId()
end

return interface("INetworkPlayer", INetworkPlayer)
