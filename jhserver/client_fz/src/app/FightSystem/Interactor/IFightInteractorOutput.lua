local interface = require("third.class.interface")
local IFightInteractorOutput = {}

function IFightInteractorOutput:initFight(team1, team2)
end

function IFightInteractorOutput:onStartFight()
end


return interface("IFightInteractorOutput", IFightInteractorOutput)
