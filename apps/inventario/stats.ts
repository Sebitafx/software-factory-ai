export type Row = { id:number; name:string; category:string; stock:number; minimum:number };
export const low = (item:Pick<Row,'stock'|'minimum'>) => item.stock <= item.minimum;
export const totals = (rows:Row[]) => [rows.length,rows.reduce((sum,r)=>sum+r.stock,0),rows.filter(low).length];
