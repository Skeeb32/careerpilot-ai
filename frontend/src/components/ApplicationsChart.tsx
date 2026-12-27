import {Area,AreaChart,CartesianGrid,ResponsiveContainer,Tooltip,XAxis,YAxis} from 'recharts';
type Point={day:string;apps:number};
export default function ApplicationsChart({data}:{data:Point[]}){
  return <ResponsiveContainer width="100%" height="100%"><AreaChart data={data} margin={{top:10,right:5,left:-25,bottom:0}}><defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#7184f3" stopOpacity={.24}/><stop offset="96%" stopColor="#7184f3" stopOpacity={0}/></linearGradient></defs><CartesianGrid vertical={false} stroke="#edf0f5"/><XAxis dataKey="day" axisLine={false} tickLine={false} tick={{fill:'#939db0',fontSize:11}} dy={9}/><YAxis axisLine={false} tickLine={false} tick={{fill:'#a0a9b9',fontSize:10}} ticks={[0,3,6,9,12]}/><Tooltip contentStyle={{border:'1px solid #eceff5',borderRadius:12,boxShadow:'0 8px 24px #18243c12'}}/><Area type="monotone" dataKey="apps" stroke="#6578eb" strokeWidth={2.5} fill="url(#fill)"/></AreaChart></ResponsiveContainer>
}
