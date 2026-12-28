// Internal bootstrap: callable only with a valid Supabase JWT (deployment uses service_role).
Deno.serve(async (req)=>{
 if(req.method!=="POST")return new Response("Method not allowed",{status:405});
 const bearer=(req.headers.get("Authorization")||"").replace(/^Bearer\s+/i,"");
 let claims:any;try{let part=bearer.split(".")[1];if(!part)throw new Error("missing JWT payload");part=part.replace(/-/g,"+").replace(/_/g,"/");part+="=".repeat((4-part.length%4)%4);claims=JSON.parse(atob(part));}catch{return new Response("Unauthorized",{status:401});}
 if(claims.role!=="service_role")return new Response("Forbidden",{status:403});
 const base=Deno.env.get("SUPABASE_URL")?.replace(/\/+$/,"");const key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");const token=Deno.env.get("ORBIT_COLLECTOR_TOKEN");
 if(!base||!key||!token)return Response.json({error:"Missing managed Supabase or ORBIT environment"}, {status:500});
 const r=await fetch(base+"/rest/v1/rpc/orbit_bootstrap_cron",{
  method:"POST",
  headers:{apikey:key,Authorization:"Bearer "+key,"Content-Type":"application/json"},
  body:JSON.stringify({p_project_url:base,p_collector_token:token})
 });
 const body=await r.text();
 if(!r.ok)return new Response(JSON.stringify({error:"Cron bootstrap failed",status:r.status,detail:body.slice(0,500)}),{status:502,headers:{"Content-Type":"application/json"}});
 return new Response(body,{status:200,headers:{"Content-Type":"application/json"}});
});
