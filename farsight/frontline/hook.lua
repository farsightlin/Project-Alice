do
 local root="mod/Frontline/"
 local function report(msg)
  local file=io.open(root.."status","w")
  if file then file:write(tostring(msg)); file:close() end
 end
 local tick
 function alice.frontline_tick()
  local ok,err=pcall(function()
   tick=tick or assert(loadfile(root.."front.lua"))()
   tick(root)
  end)
  if not ok then report(err) end
 end
 ON_ACTION.add_daily_call("frontline_tick")
 report("ready")
end
