const assert=require('node:assert/strict'),test=require('node:test'),M=require('../site/model.js');
// Mathematical test values only; not included in dashboard data.
const fixture=Array.from({length:21},(_,i)=>({year:1996+i,district:'IA',duration:{'p.h':100+2*i},heat:{'p.h':{GTI:i+20}}}));
test('OLS exact coefficients',()=>{const f=M.ols([{x:1,y:3},{x:2,y:5},{x:3,y:7}]);assert.equal(f.a,1);assert.equal(f.b,2)});
test('constant regressor rejected',()=>assert.equal(M.ols([{x:1,y:2},{x:1,y:4}]),null));
test('ten distinct years and separate 2016',()=>{const r=M.rolling(fixture,'p.h','GTI',1996);assert.equal(r.pred.length,10);assert.equal(r.pred[0].year,2006);assert.equal(r.pred.at(-1).year,2015);assert.equal(r.hold.length,1);assert.equal(r.hold[0].year,2016);assert.equal(r.metrics.rmse,0);assert.equal(r.metrics.r2cv,1)});
test('holdout changes cannot alter CV or prediction',()=>{const modified=fixture.map(r=>r.year===2016?{...r,duration:{'p.h':999}}:r);const a=M.rolling(fixture,'p.h','GTI',1996),b=M.rolling(modified,'p.h','GTI',1996);assert.deepEqual(a.pred,b.pred);assert.equal(a.hold[0].pred,b.hold[0].pred)});
test('gap in prior years enforced',()=>{const r=M.rolling(fixture.filter(x=>x.year!==2000),'p.h','GTI',1996);assert.equal(r.pred[0].year,2007)});
test('missing thermal observations not imputed',()=>assert.equal(M.pairs([{year:2000,district:'IA',duration:{'p.h':100},heat:{}}],'p.h','GTI').length,0));
test('metrics and percentiles',()=>{const m=M.metrics([{y:10,pred:8},{y:20,pred:22}]);assert.equal(m.rmse,2);assert.equal(m.mae,2);assert.ok(Math.abs(m.mape-15)<1e-10);assert.equal(m.r2cv,1-4/225);assert.equal(M.q([1,2,3,4],.5),2.5)});
test('risk boundaries and parsing',()=>{assert.equal(M.risk(203),'MODERATE');assert.equal(M.risk(206),'HIGH');assert.equal(M.risk(222),'HIGH');assert.equal(M.risk(225),'MODERATE');assert.equal(M.risk(226),'LOW');assert.equal(M.parseDate('Apr 20'),110);assert.equal(M.parseDate('04-20'),110);assert.equal(M.parseDate('not a date'),null)});
