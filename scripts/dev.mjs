import {spawn} from 'node:child_process';
const api=spawn(process.env.PYTHON || 'python3',['-m','backend.server'],{stdio:'inherit'});
const vite=spawn(process.execPath,['--import','./scripts/platform.mjs','node_modules/vite/bin/vite.js',...process.argv.slice(2)],{stdio:'inherit'});
let done=false;function stop(code=0){if(done)return;done=true;api.kill('SIGINT');vite.kill('SIGTERM');setTimeout(()=>process.exit(code),500)}
api.on('exit',c=>{if(!done)stop(c??1)});vite.on('exit',c=>{if(!done)stop(c??1)});process.on('SIGINT',()=>stop());process.on('SIGTERM',()=>stop());
