import os,re,subprocess,time,pathlib
root=pathlib.Path('/tmp/p1-local-backend-independent.43jIUW');wrapper=root/'backend/scripts/local-db.sh'
p=subprocess.Popen([str(wrapper),'start'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
samples={};deadline=time.monotonic()+240
while p.poll() is None and time.monotonic()<deadline:
    raw=subprocess.run(['/bin/ps','-axo','pid=,ppid=,comm='],capture_output=True,text=True).stdout
    rows={}
    for line in raw.splitlines():
        fields=line.strip().split(None,2)
        if len(fields)==3:
            try:rows[int(fields[0])]=(int(fields[1]),fields[2])
            except ValueError:pass
    descendants={p.pid};changed=True
    while changed:
        before=len(descendants);descendants.update(pid for pid,(parent,_) in rows.items() if parent in descendants);changed=len(descendants)>before
    for pid in descendants-{p.pid}:
        name=rows.get(pid,(None,''))[1]
        tool=next((t for t in ('supabase','docker','limactl','ssh') if pathlib.Path(name).name==t),None)
        if not tool:continue
        line=subprocess.run(['/bin/ps','eww','-p',str(pid)],capture_output=True,text=True).stdout
        if not line.strip():continue
        def has(key,value):return re.search(r'(?:^|\s)'+re.escape(key+'='+value)+r'(?:\s|$)',line) is not None
        def present(key):return re.search(r'(?:^|\s)'+re.escape(key)+'=',line) is not None
        finding=(tool,has('HOME','/tmp/wlp1final/home'),has('DOCKER_CONFIG','/tmp/wlp1final/d'),present('DOCKER_HOST'),present('SUPABASE_ACCESS_TOKEN'),present('DOCKER_CONTEXT'))
        samples[finding]=samples.get(finding,0)+1
    time.sleep(.03)
if p.poll() is None:
    p.terminate();out,err=p.communicate(timeout=30);print('start timed out');raise SystemExit(1)
out,err=p.communicate();allowed={'Synthetic database started; host loopback tunnel closed.',''}
print('start exit:',p.returncode)
print('wrapper output:',out.strip() if out.strip() in allowed else '[suppressed unexpected output]')
print('wrapper error:',err.strip() if err.strip() in allowed else '[suppressed unexpected error]')
print('subprocess observations: tool, private-home, task-docker-config, explicit-docker-host, inherited-access-token, inherited-docker-context, samples')
for key,count in sorted(samples.items()): print(*key,count)
if p.returncode != 0:raise SystemExit(p.returncode)
