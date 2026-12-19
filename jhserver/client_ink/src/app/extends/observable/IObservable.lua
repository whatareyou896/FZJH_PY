local IObservable = {}


function IObservable:subscribe(eventName, callback)
end

function IObservable:notify(eventName, ...)
end


return IObservable