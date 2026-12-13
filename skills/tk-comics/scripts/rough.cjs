const generator = require('../assets/rough.cjs').generator()
const fs = require('node:fs')
const paths = JSON.parse(fs.readFileSync(0,'utf8'))
process.stdout.write(JSON.stringify(paths.map(([d,width],i) => {
  const options={seed:571+i,roughness:width>5?0.85:1.55,strokeWidth:width,
    disableMultiStroke:width>5,preserveVertices:true,maxRandomnessOffset:2.6}
  return generator.toPaths(generator.path(d,options)).map(p=>p.d).join(' ')
})))
