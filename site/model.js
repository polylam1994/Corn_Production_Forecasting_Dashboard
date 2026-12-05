/* Pure, testable statistics. All calculations use finite observations only. */
(function(root){'use strict';
const indices=['GDD1030','GDD834','KDD1030','KDD834','CHU','GTI'];
const intervals={'p.h':'Full growing season','p.s':'Vegetative','s.h':'Reproductive','s.d':'R-1 · Silking to dough','d.d':'R-2 · Dough to dent','d.m':'R-3 · Dent to maturity','m.h':'R-4 · Maturity to harvest'};
const stages=['Planting','Emergence','Tasseling','Silking','Milk','Dough','Dent','Maturity','Harvest'];
const districts=['IANW','IANC','IANE','IACW','IAC','IACE','IASW','IASC','IASE'];
const best=k=>['p.s','s.d'].includes(k)?'CHU':'GTI';
const type=k=>k.startsWith('GDD')?'Linear':k.startsWith('KDD')?'Bilinear':'Nonlinear';
const finite=x=>typeof x==='number'&&Number.isFinite(x);
const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
const sd=a=>a.length>1?Math.sqrt(a.reduce((s,x)=>s+(x-mean(a))**2,0)/(a.length-1)):null;
const q=(a,p)=>{if(!a.length)return null;let b=[...a].sort((x,y)=>x-y),i=(b.length-1)*p,j=Math.floor(i);return b[j]+(b[Math.min(j+1,b.length-1)]-b[j])*(i-j)};
const stats=a=>{a=a.filter(finite);let m=mean(a),s=sd(a);return {n:a.length,mean:m,sd:s,min:q(a,0),max:q(a,1),cv:m&&s!==null?s/m*100:null,p05:q(a,.05),p25:q(a,.25),p50:q(a,.5),p75:q(a,.75),p90:q(a,.9),p95:q(a,.95)}};
function ols(p){if(p.length<2)return null;let x=mean(p.map(r=>r.x)),y=mean(p.map(r=>r.y)),ss=p.reduce((a,r)=>a+(r.x-x)**2,0);if(ss<=1e-12)return null;let b=p.reduce((a,r)=>a+(r.x-x)*(r.y-y),0)/ss;return {a:y-b*x,b}}
function pairs(rows,k,i){return rows.filter(r=>finite(r.duration[k])&&r.duration[k]>0&&finite(r.heat[k]?.[i])).map(r=>({year:r.year,district:r.district,x:r.heat[k][i],y:r.duration[k]}))}
function rolling(rows,k,i,start){let p=pairs(rows,k,i),pred=[],hold=[];for(let year=start+10;year<=2016;year++){let tr=p.filter(r=>r.year>=start&&r.year<year&&r.year<2016);if(new Set(tr.map(r=>r.year)).size<10)continue;let fit=ols(tr);if(!fit)continue;for(let r of p.filter(r=>r.year===year)){(year===2016?hold:pred).push({...r,pred:fit.a+fit.b*r.x,trainYears:new Set(tr.map(t=>t.year)).size})}}return {pred,hold,metrics:metrics(pred)}}
function metrics(p){if(!p.length)return {n:0};let m=mean(p.map(r=>r.y)),mse=mean(p.map(r=>(r.y-r.pred)**2)),rmse=Math.sqrt(mse),sst=p.reduce((s,r)=>s+(r.y-m)**2,0),fit=ols(p.map(r=>({x:r.pred,y:r.y})));return {n:p.length,mape:mean(p.map(r=>Math.abs((r.y-r.pred)/r.y)))*100,rmse,nrmse:rmse/m*100,mae:mean(p.map(r=>Math.abs(r.y-r.pred))),r2cv:1-mse/m**2,r2:sst?1-mse*p.length/sst:null,slope:fit?.b??null,calibration:fit&&sst?1-p.reduce((s,r)=>s+(r.y-fit.a-fit.b*r.pred)**2,0)/sst:null}}
function risk(d){return d>=206&&d<=222?'HIGH':d>=203&&d<=225?'MODERATE':'LOW'}
function parseDate(s){let a=s.trim(),m=a.match(/^(\d{1,2})[-/](\d{1,2})$/),month,day;if(m){month=+m[1];day=+m[2]}else{m=a.match(/^([A-Za-z]{3,9})\s+(\d{1,2})$/);if(!m)return null;let names=['january','february','march','april','may','june','july','august','september','october','november','december'];month=names.findIndex(n=>n===m[1].toLowerCase()||n.slice(0,3)===m[1].toLowerCase())+1;day=+m[2]}let d=new Date(Date.UTC(2001,month-1,day));if(month<1||month>12||day<1||d.getUTCMonth()!==month-1||d.getUTCDate()!==day)return null;return Math.round((+d-Date.UTC(2001,0,1))/86400000)+1}
function dateLabel(d){return finite(d)?new Date(Date.UTC(2001,0,Math.round(d))).toLocaleDateString('en-US',{month:'short',day:'numeric',timeZone:'UTC'}):'—'}
const api={indices,intervals,stages,districts,best,type,finite,mean,sd,q,stats,ols,pairs,rolling,metrics,risk,parseDate,dateLabel};if(typeof module!=='undefined')module.exports=api;else root.Corn=api;
})(typeof globalThis!=='undefined'?globalThis:this);
