local ffi=require("ffi")
ffi.cdef[[void command_move_army(int32_t unit, int32_t target, bool reset);]]
local C,A,P,N=ffi.C,ARMY,PROVINCE,NATION
local function tag(n)
 local x=NATIONAL_IDENTITY.get_identifying_int(IDENTITY_HOLDER.get_identity(N.get_identity_holder(n)))
 return string.char(bit.band(bit.rshift(x,16),255),bit.band(bit.rshift(x,8),255),bit.band(x,255))
end
local function owner(p)
 return PROVINCE_CONTROL.get_nation(P.get_province_control(p))
end
local function strength(a)
 local count=A.get_range_length_army_membership(a)
 local power,org,locked,key=0,0,false,-1
 for i=0,count-1 do
  local r=ARMY_MEMBERSHIP.get_regiment(A.get_item_from_range_army_membership(a,i))
  if i==0 then key=r end
  power=power+REGIMENT.get_strength(r)
  org=org+REGIMENT.get_org(r)
  locked=locked or REGIMENT.get_automation(r)>=0
 end
 return power,org/math.max(1,count),locked,key
end
local function busy(a)
 return A.get_black_flag(a) or A.get_is_retreating(a) or A.get_is_rebel_hunter(a)
 or A.get_moving_to_merge(a) or A.get_is_ai_controlled(a) or A.get_special_order(a)~=0
 or ARMY_TRANSPORT.get_navy(A.get_army_transport(a))>=0
 or ARMY_BATTLE_PARTICIPATION.get_battle(A.get_army_battle_participation(a))>=0
end
local edges={}
local function neighbors(p)
 if edges[p] then return edges[p] end
 local list={}
 -- The generated Lua wrapper with the same name resolves to blocking_prov.
 for i=0,C.alice_province_get_range_province_adjacency_as_connected_provinces(p)-1 do
  local e=C.alice_province_get_index_province_adjacency_as_connected_provinces(p,i)
  if bit.band(PROVINCE_ADJACENCY.get_type(e),8)==0 then
   local q=PROVINCE_ADJACENCY.get_connected_provinces(e,0)
   if q==p then q=PROVINCE_ADJACENCY.get_connected_provinces(e,1) end
   if q>=0 then list[#list+1]=q end
  end
 end
 edges[p]=list
 return list
end
local function enemyPower(p,n)
 local sum=0
 for i=0,P.get_range_length_army_location(p)-1 do
  local a=ARMY_LOCATION.get_army(P.get_item_from_range_army_location(p,i))
  local b=ARMY_CONTROL.get_controller(A.get_army_control(a))
  if b>=0 and MILITARY.at_war(n,b) then sum=sum+strength(a) end
 end
 return sum
end
local pending,day,previous={},0,-1
local session=tostring({}):match("%S+$")..os.time()
local function turn(root)
 local n=STATE.player()
 if n<0 then return end
 if previous~=n then previous=n; pending={}; day=0 end
 day=day+1
 local token=session.."-"..n
 local orders={}
 local file=io.open(root.."orders","r")
 if file then
  local id,expiry=(file:read("*l") or ""):match("^(%S+) (%d+)")
  if id==token and tonumber(expiry)>=os.time() then
   for line in file:lines() do
    local k,m,b=line:match("^(%d+_%d+) ([12]) (%d+)$")
    if k then orders[k]={mode=tonumber(m),border=tonumber(b)} end
   end
  end
  file:close()
 end
 local friendly={[n]=true}
 for i=0,N.get_range_length_overlord(n)-1 do
  local b=OVERLORD.get_subject(N.get_item_from_range_overlord(n,i))
  if b>=0 and not MILITARY.at_war(n,b) then friendly[b]=true end
 end
 local armies,held,reserved,fronts,wars={},{},{},{},{}
 local out={token.." "..tag(n).." "..day}
 for i=0,N.get_range_length_army_control(n)-1 do
  local a=ARMY_CONTROL.get_army(N.get_item_from_range_army_control(n,i))
  local p=ARMY_LOCATION.get_location(A.get_army_location(a))
  local pow,org,lock,r=strength(a)
  if p>=0 and r>=0 then
   local key=a.."_"..r
   local o=orders[key]
   local u={a=a,p=p,key=key,pow=pow,org=org,o=o}
   armies[#armies+1]=u
   local job=pending[key]
   if not o then u.state="manual"
   elseif lock or busy(a) then u.state="busy"
   elseif not friendly[owner(p)] then u.state="outside"
   elseif job and job.to~=p and day-job.day<60 and job.b==o.border and job.m==o.mode
    and owner(job.to)==job.control then
    u.state="march"; u.to=job.to; reserved[job.to]=true
   else held[p]=(held[p] or 0)+1 end
   if u.state~="march" then pending[key]=nil end
  end
 end
 for ally in pairs(friendly) do
 for i=0,N.get_range_length_province_control(ally)-1 do
  local p=PROVINCE_CONTROL.get_province(N.get_item_from_range_province_control(ally,i))
  for _,q in ipairs(neighbors(p)) do
   local b=owner(q)
   if b>=0 and not friendly[b] then
    if not fronts[b] then
     fronts[b]={}; wars[b]=MILITARY.at_war(n,b)
     out[#out+1]="B "..b.." "..tag(b).." "..(wars[b] and 1 or 0)
    end
    local line=fronts[b]
    line[p]=line[p] or {}
    table.insert(line[p],q)
   end
  end
 end
 end
 local function move(u,to,state)
  local b=owner(to)
  if not friendly[b] and (b<0 or not wars[b] or u.o.mode~=2) then return end
  C.command_move_army(u.a,to,true)
  u.state=state; u.to=to; reserved[to]=true
  held[u.p]=held[u.p]-1
  pending[u.key]={from=u.p,to=to,day=day,b=u.o.border,m=u.o.mode,control=b}
 end
 for _,u in ipairs(armies) do
  if not u.state then
   local p,b=u.p,u.o.border
   local line=fronts[b]
   u.state="wait"
   if line then
    local best,weight=nil,math.huge
    if line[p] and wars[b] and u.o.mode==2 and u.org>=0.45 and u.pow>=0.8 then
     for _,q in ipairs(line[p]) do
      local w=enemyPower(q,n)
      if not reserved[q] and w<weight and u.pow>=w*1.3 then best=q; weight=w end
     end
    end
    if best then move(u,best,"attack")
    elseif line[p] and held[p]<=1 then u.state="hold"
    else
     local queue,seen,j={p},{[p]=true},1
     local fallback
     while j<=#queue do
      local x=queue[j]; j=j+1
      if line[x] and not reserved[x] then
       if not held[x] or held[x]==0 then best=x;break end
       if x~=p and held[x]==1 then fallback=fallback or x end
      end
      for _,q in ipairs(neighbors(x)) do
       if not seen[q] and friendly[owner(q)] then seen[q]=true;queue[#queue+1]=q end
      end
     end
     if best then move(u,best,"fill")
     elseif fallback and not line[p] then move(u,fallback,"fill")
     else u.state=line[p] and "hold" or "wait" end
    end
   end
  end
  out[#out+1]=table.concat({"A",u.key,P.get_provid(u.p),math.floor(u.pow*3000+.5),math.floor(u.org*100+.5),u.state,u.to and P.get_provid(u.to) or 0}," ")
 end
 local f=assert(io.open(root.."snapshot","w"))
 f:write(table.concat(out,"\n"),"\nEND\n"); f:close()
end
return turn
