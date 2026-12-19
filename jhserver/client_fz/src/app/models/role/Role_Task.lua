local Role_Task = {}

--角色默认 teacherTask 就是空表；Lua 中 table == {} 永远为 false，不能在空状态时
--依赖那个比较初始化。所有师门任务读写都先经过这里补齐缺失字段。
local function ensureTeacherTaskState(role)
    local state = role.teacherTask
    if type(state) ~= "table" then
        state = {}
        role.teacherTask = state
    end
    state.count = tonumber(state.count) or 0
    state.dCount = tonumber(state.dCount) or 0
    state.refreshCount = tonumber(state.refreshCount) or 0
    state.appointRefreshCount = tonumber(state.appointRefreshCount) or 0
    state.appointCount = tonumber(state.appointCount) or 0
    state.ContributionPoint = tonumber(state.ContributionPoint) or 0
    state.awardSequence = tonumber(state.awardSequence) or 0
    if state.date == nil then
        state.date = tonumber(Helper:date("%Y%m%d", tonumber(GetTime()) - 5 * 3600))
    end
    if state.giveUpTime == nil then
        state.giveUpTime = 0
    end
    if type(state.taskTab) ~= "table" then
        state.taskTab = {}
    end
    if type(state.receiveTask) ~= "table" then
        state.receiveTask = tonumber(state.receiveTask) or 0
    elseif next(state.receiveTask) == nil then
        state.receiveTask = 0
    end
    if type(state.isAppoint) == "table" and next(state.isAppoint) == nil then
        state.isAppoint = 0
    elseif state.isAppoint == nil then
        state.isAppoint = "N"
    end
    state.isComplete = state.isComplete or "N"
    return state
end

-- 任务
function Role_Task:getTasks()
    return self:getAttr("tasks")
end

function Role_Task:setTask(taskId, task)
    local tasks = self.tasks
    if not tasks then
        tasks = {}
    end
    tasks[taskId] = task
end

function Role_Task:getTask(taskId)
    local tasks = self.tasks
    if not tasks[taskId] then
    else
        return tasks[taskId]
    end
end

--判断当前是否有师门任务
function Role_Task:getCurrTeacherTaskState()
    return type(self.teacherTask) == "table"
end
--设置师门任务
function Role_Task:setCurrTeacherTask(tab)
    self.teacherTask = type(tab) == "table" and tab or {}
    ensureTeacherTaskState(self)
end
function Role_Task:getTeacherTask()
    return ensureTeacherTaskState(self)
end
--设置当前任务列表
function Role_Task:setTeacherTaskTab(tab)
    local state = ensureTeacherTaskState(self)
    if tab then
        state.taskTab = tab
    end
end
--接取任务后在任务列表中删除该任务
function Role_Task:removeTaskFromTeacherTaskTab(taskId)
    if taskId then
        local state = ensureTeacherTaskState(self)
        local remaining = {}
        for _, v in pairs(state.taskTab) do
            if not (v and tostring(v.taskId) == tostring(taskId)) then
                remaining[#remaining + 1] = v
            end
        end
        state.taskTab = remaining
    end
end
--接取师门任务
function Role_Task:setReceiveTask(task)
    if type(task) == "table" and next(task) ~= nil then
        local state = ensureTeacherTaskState(self)
        if state.receiveTask == 0 then
            state.receiveTask = task
        else
            PopText("当前任务尚未完成")
        end
    end
end
function Role_Task:getReceiveTask()
    return ensureTeacherTaskState(self).receiveTask
end
function Role_Task:getTeacherTaskTab()
    return ensureTeacherTaskState(self).taskTab
end
--是否指派师门任务
function Role_Task:getCurrTeacherTaskIsAppoint()
    if self.teacherTask and self.teacherTask ~= nil then
        if self.appointTeacherTask and self.appointTeacherTask ~= nil then
            return true
        end
        return false
    end
    return false
end
function Role_Task:getTeacherTaskAttr(name)
    return ensureTeacherTaskState(self)[name]
end
function Role_Task:setTeacherTaskAttr(name, value)
    local state = ensureTeacherTaskState(self)
    state[name] = value
    ensureTeacherTaskState(self)
end
--设置指派师门任务信息
function Role_Task:setAppointTeacherTask(tab)
    if tab and type(tab) == "table" then
        self.appointTeacherTask = tab
    else
        -- assert(tab,"设置指派师门任务tab是个空值")
        -- assert(type(tab) == "table","设置指派师门任务tab是个空值")
    end
end
function Role_Task:obTask()
    local ControllLayer = require("app.views.layer.ControllLayer"):getInstance()
    ControllLayer:pushLayer("ReceiveTeacherTaskLayer")
    local ReceiveTeacherTaskLayer = ControllLayer:getLayer("ReceiveTeacherTaskLayer")
    ReceiveTeacherTaskLayer:initLayer()
end
function Role_Task:obAppoint()
    local ControllLayer = require("app.views.layer.ControllLayer"):getInstance()
    ControllLayer:pushLayer("AppointRecordTeacherTaskLayer")
    local ReceiveTeacherTaskLayer = ControllLayer:getLayer("AppointRecordTeacherTaskLayer")
    ReceiveTeacherTaskLayer:initLayer()
end
function Role_Task:obRule()
    local ControllLayer = require("app.views.layer.ControllLayer"):getInstance()
    ControllLayer:pushLayer("ShiMenQingGuiLayer")
    local ShiMenQingGuiLayer = ControllLayer:getLayer("ShiMenQingGuiLayer")
    ShiMenQingGuiLayer:initLayer()
end
--放弃师门任务
function Role_Task:giveUpTeacherTask()
    local TeacherTask = require("app.models.task.teacherTask.teacherTask")
    local receiveTask = TeacherTask:getTeacherTaskAttr("receiveTask")
    if type(receiveTask) ~= "table" or next(receiveTask) == nil then
        return false
    end
    local money = tonumber(self:getAttr("money")) or 0
    if money < 100 then
        PopText("碎银不足")
        return false
    end
    if receiveTask and receiveTask.itemId and receiveTask.taskType == 2 then
        local item = self:getItem(receiveTask.itemId)
        if item then
            self:addItemCount(receiveTask.itemId, 0 - item.count)
        end
    elseif receiveTask and receiveTask.itemId and receiveTask.taskType == 4 then
        if receiveTask.itemId ~= nil and receiveTask.itemId ~= 0 then
            local item = self:getItem(receiveTask.itemId)
            if item then
                self:addItemCount(receiveTask.itemId, 0 - item.count)
            end
        end
        if receiveTask.itemgift ~= nil and receiveTask.itemgift ~= 0 then
            local item = self:getItem(receiveTask.itemgift)
            if item then
                self:addItemCount(receiveTask.itemgift, 0 - item.count)
            end
        end
        if receiveTask.daoju ~= nil and receiveTask.daoju ~= 0 then
            if type(receiveTask.daoju) == "table" then
                for k, v in pairs(receiveTask.daoju) do
                    if self:getItem(v) ~= nil then
                        self:addItemCount(v, 0 - self:getItem(v).count)
                    end
                end
            else
                local item = self:getItem(receiveTask.daoju)
                if item then
                    self:addItemCount(receiveTask.daoju, 0 - item.count)
                end
            end
        end
        if self:getItem("shimenwupin30") ~= nil then
            self:addItemCount("shimenwupin30", -1)
        end
        if self:getItem("shimenwupin35") ~= nil then
            self:addItemCount("shimenwupin35", 0 - self:getItem("shimenwupin35").count)
        end
        if self:getItem("shimenwupin34") ~= nil then
            self:addItemCount("shimenwupin34", 0 - self:getItem("shimenwupin34").count)
        end
        if self:getItem("shimenwupin36") ~= nil then
            self:addItemCount("shimenwupin36", 0 - self:getItem("shimenwupin36").count)
        end
    -- role:addItemCount("shimenwupin35",0 - role:getItem("shimenwupin35").count)
    end
    TeacherTask:setTeacherTaskAttr("receiveTask", 0)
    TeacherTask:setTeacherTaskAttr("isAppoint", "N")
    TeacherTask:setTeacherTaskAttr("count",
        math.max(0, (tonumber(TeacherTask:getTeacherTaskAttr("count")) or 0) - 1))
    TeacherTask:setTeacherTaskAttr("isComplete", "N")
    TeacherTask:setTeacherTaskAttr("giveUpTime", GetTime() + 5 * 60)
    self:removeRoleCurrState(ROLE_CURR_STATE_SHIMEN)
    self:addAttr("money", -100)
    User:saveRole()
    PopText("碎银-100")
    PopText("任务已放弃")
    return true
end

-----------------------------------------------------------------------------------------------------------
--停止师门挂机
function Role_Task:stopTeacherGuaJiTask()
    local TeacherGuaJiTaskUtil = require("app.models.task.teacherGuaJiTask.TeacherGuaJiTaskUtil")
    local role = User:getRole()
    local teacherGuaJiTask = role:getAttr("teacherGuaJiTask")
    if not MapIsEmpty(teacherGuaJiTask) then
        for taskId, task in pairs(teacherGuaJiTask) do
            local state = task.state
            if state == TASK_STATE_GUAJI then
                TeacherGuaJiTaskUtil:cancelTask(task)
                break
            end
        end
    end
end

--刷新师门挂机任务
function Role_Task:updateTeacherGuaJiTask()
    local TeacherGuaJiTaskUtil = require("app.models.task.teacherGuaJiTask.TeacherGuaJiTaskUtil")
    local role = User:getRole()
    local teacherGuaJiTask = role:getAttr("teacherGuaJiTask")
    if not MapIsEmpty(teacherGuaJiTask) then
        for taskId, task in pairs(teacherGuaJiTask) do
            TeacherGuaJiTaskUtil:refreshRoleTask(task)
        end
    end
end

function Role_Task:setHangUpSystem(system)
    self.__hangUpSystem = system
end

function Role_Task:getHangUpSystem()
    return self.__hangUpSystem
end

function Role_Task:saveHangUpVersion(version)
    self.hangUpTasks.__ver = version
end

function Role_Task:loadHangUpVersion()
    return self.hangUpTasks.__ver
end

function Role_Task:saveCurrHangUpTaskId(taskId)
    self.hangUpTasks.__currHangUpTaskId = taskId
end

function Role_Task:loadCurrHangUpTaskId()
    return self.hangUpTasks.__currHangUpTaskId
end

function Role_Task:getHangUpTaskData(taskId)
    return self.hangUpTasks.__tasks[taskId]
end

function Role_Task:saveHangUpTaskData(taskId, data)
    self.hangUpTasks.__tasks[taskId] = data
end

function Role_Task:setLiLianTaskSystem(system)
    self.__liLianSystem = system
end

function Role_Task:getLiLianTaskSystem()
    return self.__liLianSystem
end

return Role_Task
