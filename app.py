import os,csv,re,webbrowser,urllib.parse,math
from datetime import datetime,date
import tkinter as tk
from tkinter import filedialog,messagebox
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from pymongo import MongoClient
from bson import ObjectId
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfgen import canvas
from dotenv import load_dotenv

load_dotenv()

def n(x):
    try:return float(str(x).replace(",","").replace("₹","").strip() or 0)
    except:return 0.0
def rs(x):return f"₹{x:,.2f}"

def opt_num(value):
    """Parse option-chain numbers; '-', blanks and missing cells stay None."""
    text = str(value if value is not None else "").strip().replace(",", "").replace("₹", "")
    if text in ("", "-", "—", "NA", "N/A"):
        return None
    try:
        return float(text)
    except (TypeError, ValueError):
        return None

def strike_key(value):
    return f"{float(value):g}"

def classify_oi_change(premium_delta, oi_delta):
    """Return the four OI positioning labels from premium/OI movement."""
    if premium_delta is None or oi_delta is None:
        return "Insufficient data"
    if premium_delta > 0 and oi_delta > 0:
        return "Fresh Long Build-up"
    if premium_delta < 0 and oi_delta > 0:
        return "Short Build-up"
    if premium_delta > 0 and oi_delta < 0:
        return "Short Covering"
    if premium_delta < 0 and oi_delta < 0:
        return "Long Unwinding"
    if premium_delta == 0 and oi_delta == 0:
        return "No change"
    return "No clear signal"

class App(tb.Window):
 def __init__(self):
  super().__init__(themename="darkly");self.title("TradePulse | Trading Desk");self.geometry("1250x780");self.minsize(1000,650)
  self.client=None;self.col=None;self.oi_current={};self.oi_series_key='';self.oi_compared_with=None;self.oi_latest_filename='';self.bs_result_labels={};self.build();self.connect()
 def build(self):
  h=tb.Frame(self,padding=16);h.pack(fill=X)
  tb.Label(h,text="TRADEPULSE",font=("Segoe UI",23,"bold"),bootstyle="info").pack(side=LEFT)
  self.db=tb.Label(h,text="● MongoDB disconnected",bootstyle="danger");self.db.pack(side=RIGHT)
  self.nb=tb.Notebook(self);self.nb.pack(fill=BOTH,expand=True,padx=14,pady=10)
  self.dash=tb.Frame(self.nb,padding=18);self.journal=tb.Frame(self.nb,padding=18);self.oi=tb.Frame(self.nb,padding=18);self.calculator=tb.Frame(self.nb,padding=18);self.tips=tb.Frame(self.nb,padding=18)
  for f,t in [(self.dash,"Dashboard"),(self.journal,"Trading Journal"),(self.oi,"OI CSV Import"),(self.calculator,"B&S Calculator"),(self.tips,"WhatsApp Tips")]:self.nb.add(f,text=t)
  self.dashboard();self.journal_ui();self.oi_ui();self.calculator_ui();self.tip_ui()
 def connect(self):
  try:
   self.client=MongoClient(os.getenv("MONGODB_URI","mongodb://localhost:27017"),serverSelectionTimeoutMS=3000);self.client.admin.command("ping")
   db=self.client[os.getenv("MONGODB_DATABASE","tradepulse")];self.col=db.trades;self.snaps=db.option_snapshots;self.bs_settings=db.app_settings
   self.db.configure(text="● MongoDB connected",bootstyle="success")
   saved_series=self.bs_settings.find_one({"_id":"mcx_series_label"})
   if saved_series and hasattr(self,"oi_series_var"):
    self.oi_series_var.set(saved_series.get("value",""))
   saved=self.bs_settings.find_one({"_id":"black_scholes"})
   if saved and hasattr(self,"bs_vars"):
    if saved.get("spot") is not None:self.bs_vars["spot"].set(str(saved["spot"]))
    if saved.get("risk_free_rate_pct") is not None:self.bs_vars["rate"].set(str(saved["risk_free_rate_pct"]))
    if saved.get("dividend_amount") is not None:self.bs_vars["dividend"].set(str(saved["dividend_amount"]))
    if saved.get("ex_dividend_date"):self.bs_vars["ex_div_date"].set(str(saved["ex_dividend_date"]))
   self.refresh();self.refresh_latest_oi()
  except Exception as e:
   self.db.configure(text="● MongoDB unavailable",bootstyle="danger")
   messagebox.showwarning("MongoDB",f"Start local MongoDB or configure MONGODB_URI.\n\n{e}")
 def dashboard(self):
  tb.Label(self.dash,text="Your trading desk",font=("Segoe UI",24,"bold")).pack(anchor=W)
  self.kpis={}
  row=tb.Frame(self.dash);row.pack(fill=X,pady=16)
  for k,t in [("pnl","NET P&L"),("count","TRADES"),("win","WIN RATE"),("open","OPEN TRADES")]:
   box=tb.Frame(row,padding=16,bootstyle="secondary");box.pack(side=LEFT,expand=True,fill=X,padx=5)
   tb.Label(box,text=t).pack(anchor=W);v=tb.Label(box,text="—",font=("Segoe UI",20,"bold"),bootstyle="info");v.pack(anchor=W,pady=6);self.kpis[k]=v
  tb.Button(self.dash,text="＋ Add trade",bootstyle="info",command=self.form).pack(anchor=W,pady=10)
  self.recent=tb.Treeview(self.dash,columns=("date","symbol","side","entry","exit","pnl"),show="headings",height=13)
  for c in self.recent["columns"]:self.recent.heading(c,text=c.upper());self.recent.column(c,width=150)
  self.recent.pack(fill=BOTH,expand=True,pady=10)
 def journal_ui(self):
  bar=tb.Frame(self.journal);bar.pack(fill=X)
  tb.Label(bar,text="Trade journal",font=("Segoe UI",22,"bold")).pack(side=LEFT)
  for txt,cmd in [("＋ New trade",self.form),("Export CSV",self.csv),("Export PDF",self.pdf)]:tb.Button(bar,text=txt,command=cmd).pack(side=RIGHT,padx=4)
  f=tb.Frame(self.journal);f.pack(fill=X,pady=12)
  self.q=tk.StringVar();self.fd=tk.StringVar();self.td=tk.StringVar()
  tb.Entry(f,textvariable=self.q,width=22).pack(side=LEFT,padx=4);tb.Label(f,text="Search").pack(side=LEFT)
  tb.Entry(f,textvariable=self.fd,width=13).pack(side=LEFT,padx=4);tb.Label(f,text="From YYYY-MM-DD").pack(side=LEFT)
  tb.Entry(f,textvariable=self.td,width=13).pack(side=LEFT,padx=4);tb.Label(f,text="To").pack(side=LEFT)
  tb.Button(f,text="Apply",command=self.refresh).pack(side=LEFT,padx=8)
  self.tree=tb.Treeview(self.journal,columns=("date","symbol","side","qty","entry","exit","sl","target","pnl","status"),show="headings")
  for c,w in zip(self.tree["columns"],[100,120,70,60,80,80,80,80,105,80]):self.tree.heading(c,text=c.upper());self.tree.column(c,width=w,anchor=CENTER)
  self.tree.pack(fill=BOTH,expand=True)
  b=tb.Frame(self.journal);b.pack(fill=X,pady=8)
  tb.Button(b,text="Edit selected",command=self.edit).pack(side=LEFT,padx=4);tb.Button(b,text="Delete selected",bootstyle="danger",command=self.delete).pack(side=LEFT,padx=4)
 def oi_ui(self):
  tb.Label(self.oi,text="Option-chain snapshot intelligence",font=("Segoe UI",22,"bold")).pack(anchor=W)
  tb.Label(self.oi,text="Upload successive NSE CSV or MCX Commodity Excel / CSV snapshots. TradePulse compares matching strikes independently for CE and PE; MCX OI is measured in lots. Commodity comparisons are grouped by normalized file name to avoid mixing contracts.",bootstyle="secondary").pack(anchor=W,pady=5)
  bar=tb.Frame(self.oi);bar.pack(fill=X,pady=8)
  tb.Label(bar,text="Market").pack(side=LEFT,padx=(0,5))
  self.oi_market_var=tk.StringVar(value="NSE")
  self.oi_market_box=tb.Combobox(bar,textvariable=self.oi_market_var,values=["NSE","MCX Commodity"],state="readonly",width=17)
  self.oi_market_box.pack(side=LEFT,padx=(0,12))
  self.oi_market_box.bind("<<ComboboxSelected>>",lambda _e:self.refresh_latest_oi())
  tb.Button(bar,text="＋ Upload option-chain file",bootstyle="info",command=self.import_csv).pack(side=LEFT,padx=(0,12))
  tb.Label(bar,text="Strike price").pack(side=LEFT)
  self.strike_query=tk.StringVar()
  entry=tb.Entry(bar,textvariable=self.strike_query,width=14);entry.pack(side=LEFT,padx=6)
  entry.bind("<Return>",lambda _e:self.analyze_strike())
  tb.Button(bar,text="Check strike",bootstyle="success",command=self.analyze_strike).pack(side=LEFT,padx=5)
  seriesbar=tb.Frame(self.oi);seriesbar.pack(fill=X,pady=(0,5))
  tb.Label(seriesbar,text="MCX commodity / expiry key (keep same for successive snapshots):").pack(side=LEFT)
  self.oi_series_var=tk.StringVar(value="")
  tb.Entry(seriesbar,textvariable=self.oi_series_var,width=30).pack(side=LEFT,padx=7)
  tb.Label(seriesbar,text="Example: GOLD 05JAN2027. Ignored for NSE.",bootstyle="secondary").pack(side=LEFT)
  self.oinfo=tb.Label(self.oi,text="No snapshot imported yet",bootstyle="secondary");self.oinfo.pack(anchor=W,pady=6)
  self.oi_stats=tb.Label(self.oi,text="OI snapshot statistics will appear here after comparison.",bootstyle="secondary");self.oi_stats.pack(anchor=W,pady=(0,6))
  manage=tb.Frame(self.oi);manage.pack(fill=X,pady=(0,8))
  tb.Button(manage,text="Snapshot history / delete",command=self.manage_oi_history).pack(side=LEFT,padx=(0,6))
  tb.Button(manage,text="Export OI analysis CSV",command=self.export_oi_csv).pack(side=LEFT,padx=6)
  tb.Button(manage,text="Flush ALL OI data",bootstyle="danger",command=self.flush_oi_data).pack(side=RIGHT)
  self.strike_result=tb.Label(self.oi,text="Enter a strike price or select a row below. The CE and PE signals will appear separately.",font=("Segoe UI",11,"bold"),wraplength=1100);self.strike_result.pack(anchor=W,pady=5)
  cards=tb.Frame(self.oi);cards.pack(fill=X,pady=6)
  ce_box=tb.Labelframe(cards,text="CALL OPTION (CE)",padding=12);ce_box.pack(side=LEFT,fill=BOTH,expand=True,padx=(0,6))
  pe_box=tb.Labelframe(cards,text="PUT OPTION (PE)",padding=12);pe_box.pack(side=LEFT,fill=BOTH,expand=True,padx=(6,0))
  self.ce_signal=tb.Label(ce_box,text="Waiting for comparison",font=("Segoe UI",15,"bold"),wraplength=470);self.ce_signal.pack(anchor=W)
  self.ce_metrics=tb.Label(ce_box,text="Premium Δ: —     OI Δ: —\nCurrent LTP: —     Current OI: —",justify=LEFT);self.ce_metrics.pack(anchor=W,pady=(6,0))
  self.pe_signal=tb.Label(pe_box,text="Waiting for comparison",font=("Segoe UI",15,"bold"),wraplength=470);self.pe_signal.pack(anchor=W)
  self.pe_metrics=tb.Label(pe_box,text="Premium Δ: —     OI Δ: —\nCurrent LTP: —     Current OI: —",justify=LEFT);self.pe_metrics.pack(anchor=W,pady=(6,0))
  tb.Label(self.oi,text="ALL STRIKES — click a row to inspect its CE and PE signals",font=("Segoe UI",10,"bold")).pack(anchor=W,pady=(8,4))
  self.oitree=tb.Treeview(self.oi,columns=("strike","ce_dp","ce_doi","ce_signal","pe_dp","pe_doi","pe_signal"),show="headings",height=12)
  headings=[("strike","STRIKE",90),("ce_dp","CE PREMIUM Δ",110),("ce_doi","CE OI Δ",105),("ce_signal","CE POSITIONING",190),("pe_dp","PE PREMIUM Δ",110),("pe_doi","PE OI Δ",105),("pe_signal","PE POSITIONING",190)]
  for col,title,width in headings:
   self.oitree.heading(col,text=title);self.oitree.column(col,width=width,anchor=CENTER)
  self.oitree.pack(fill=BOTH,expand=True,pady=(0,8))
  self.oitree.bind("<<TreeviewSelect>>",self.on_oi_row_select)
  tb.Label(self.oi,text="MCX input mapping: CALLS OI (Lots) / LTP on the left, Strike Price in the centre, PUTS LTP / OI (Lots) on the right. The workbook has no IV or underlying spot, so enter those manually in Black–Scholes. Signal reference: Premium ↓ + OI ↑ = Short Build-up • Premium ↑ + OI ↓ = Short Covering • Premium ↑ + OI ↑ = Fresh Long Build-up • Premium ↓ + OI ↓ = Long Unwinding. Deltas are computed from the two uploaded snapshots, not the CSV's daily CHNG columns.",wraplength=1100,bootstyle="secondary").pack(anchor=W)

 def classify(self,dp,doi):
  return classify_oi_change(dp,doi)

 def oi_market_value(self):
  selected=self.oi_market_var.get() if hasattr(self,"oi_market_var") else "NSE"
  return "MCX" if selected.lower().startswith("mcx") else "NSE"

 def read_option_file_rows(self,path):
  extension=os.path.splitext(path)[1].lower()
  if extension==".xlsx":
   try:
    from openpyxl import load_workbook
   except ImportError as exc:
    raise RuntimeError("Excel support is missing. Install project requirements with: pip install -r requirements.txt") from exc
   workbook=load_workbook(path,read_only=True,data_only=True)
   try:
    worksheet=next((ws for ws in workbook.worksheets if ws.max_row and ws.max_column),None)
    if worksheet is None: raise ValueError("The Excel workbook has no populated worksheet.")
    return [["" if value is None else value for value in row] for row in worksheet.iter_rows(values_only=True)]
   finally:
    workbook.close()
  if extension==".csv":
   with open(path,encoding="utf-8-sig",newline="") as f:
    return list(csv.reader(f))
  raise ValueError("Unsupported file type. Please select .csv or .xlsx.")

 def parse_option_csv(self,path,market=None):
  market=market or self.oi_market_value()
  raw=self.read_option_file_rows(path)
  header_index=next((i for i,row in enumerate(raw[:12]) if any("STRIKE" in re.sub(r"[^A-Z0-9]","",str(x).upper()) for x in row)),None)
  if header_index is None:
   raise ValueError("Could not find a Strike / Strike Price column in the first 12 rows.")
  header=raw[header_index]
  normalised=[re.sub(r"[^A-Z0-9]","",str(value).upper()) for value in header]
  strike_index=next((i for i,key in enumerate(normalised) if "STRIKE" in key),None)
  if strike_index is None: raise ValueError("Strike column is missing.")
  has_lots_header="OILOTS" in normalised
  if market=="MCX" and not has_lots_header:
   raise ValueError("This does not look like the MCX workbook format. Expected CALLS / PUTS OI (Lots) columns.")
  if market=="NSE" and has_lots_header:
   raise ValueError("This file appears to be an MCX commodity workbook. Switch Market to MCX Commodity before importing.")

  def find_col(start,end,candidates):
   for i in range(start,min(end,len(normalised))):
    if normalised[i] in candidates:return i
   return None
  oi_names={"OI","OILOTS","OPENINTEREST","OPENINTERESTLOTS"}
  ltp_names={"LTP","LASTTRADEDPRICE"}
  iv_names={"IV","IMPLIEDVOLATILITY"}
  ce_oi=find_col(0,strike_index,oi_names)
  ce_ltp=find_col(0,strike_index,ltp_names)
  ce_iv=find_col(0,strike_index,iv_names)
  pe_ltp=find_col(strike_index+1,len(header),ltp_names)
  pe_iv=find_col(strike_index+1,len(header),iv_names)
  pe_oi=find_col(strike_index+1,len(header),oi_names)
  if None in (ce_oi,ce_ltp,pe_ltp,pe_oi):
   label="MCX Commodity CALLS / PUTS workbook" if market=="MCX" else "NSE CALLS / PUTS option-chain file"
   raise ValueError(f"Required OI and LTP columns could not be mapped for both sides. Expected the {label} layout.")
  def cell(row,index):
   return row[index] if index is not None and index<len(row) else None
  out={}
  for row in raw[header_index+1:]:
   strike_value=opt_num(cell(row,strike_index))
   if strike_value is None or strike_value<=0: continue # ignores blank rows and Total footer
   key=strike_key(strike_value)
   ce_oi_value=opt_num(cell(row,ce_oi)); ce_ltp_value=opt_num(cell(row,ce_ltp))
   pe_oi_value=opt_num(cell(row,pe_oi)); pe_ltp_value=opt_num(cell(row,pe_ltp))
   # Ignore strike placeholders where both CE and PE sides have no market data.
   if all(value is None for value in (ce_oi_value,ce_ltp_value,pe_oi_value,pe_ltp_value)):
    continue
   out[key]={
    "strike":strike_value,
    "ce":{"oi":ce_oi_value,"iv":opt_num(cell(row,ce_iv)),"ltp":ce_ltp_value},
    "pe":{"ltp":pe_ltp_value,"iv":opt_num(cell(row,pe_iv)),"oi":pe_oi_value}
   }
  if not out: raise ValueError("No valid option strikes were found in the selected file.")
  return out

 def series_key_for_file(self,path,market=None,series_label=None):
  stem=os.path.splitext(os.path.basename(path))[0].lower().strip()
  # Strip common export/version suffixes so "...-second-snapshot" and "...(2)"
  # are grouped with the original underlying/expiry file.
  stem=re.sub(r"\s*\(\d+\)$","",stem).strip()
  stem=re.sub(r"[-_\s]*(?:first|second|third|next)[-_\s]*snapshot$","",stem).strip("-_ ")
  stem=re.sub(r"[-_\s]*snapshot[-_\s]*\d+$","",stem).strip("-_ ")
  stem=re.sub(r"[-_\s]*(?:copy|updated|new)(?:[-_\s]*\d+)?$","",stem).strip("-_ ")
  selected_market=market or self.oi_market_value()
  # Keep legacy NSE series keys unchanged so existing NSE snapshots still compare.
  # MCX series are explicitly keyed by commodity + expiry to avoid cross-contract comparisons.
  if selected_market == "NSE": return stem
  label=(series_label or "").strip().lower()
  if label:
   stem=re.sub(r"[^a-z0-9]+","-",label).strip("-")
  return f"mcx::{stem}"

 def load_latest_oi(self):
  self.refresh_latest_oi()

 def _recalculate_snapshot(self,latest):
  """Rebuild the latest snapshot's signals against the surviving previous snapshot."""
  current=latest.get("data",{}) or {}
  previous_doc=self.snaps.find_one(
   {"data":{"$exists":True},"series_key":latest.get("series_key",""),"imported_at":{"$lt":latest.get("imported_at")}},
   sort=[("imported_at",-1)]
  ) if latest.get("imported_at") is not None else None
  previous=(previous_doc or {}).get("data",{}) or {}
  matched=0
  for key,row in current.items():
   old=previous.get(key)
   if old: matched+=1
   for side in ("ce","pe"):
    now_side=row.get(side,{})
    old_side=(old or {}).get(side,{})
    new_ltp=now_side.get("ltp"); new_oi=now_side.get("oi")
    old_ltp=old_side.get("ltp"); old_oi=old_side.get("oi")
    if old and None not in (new_ltp,new_oi,old_ltp,old_oi):
     dp=new_ltp-old_ltp; doi=new_oi-old_oi
     now_side.update(premium_delta=dp,oi_delta=doi,signal=self.classify(dp,doi))
    elif old:
     now_side.update(premium_delta=None,oi_delta=None,signal="Insufficient data")
    else:
     now_side.update(premium_delta=None,oi_delta=None,signal="Baseline / new strike")
  self.snaps.update_one({"_id":latest["_id"]},{"$set":{"data":current,"compared_with":previous_doc.get("filename") if previous_doc else None,"matched_strikes":matched}})
  latest["data"]=current
  latest["compared_with"]=previous_doc.get("filename") if previous_doc else None
  latest["matched_strikes"]=matched
  return latest

 def signal_counts(self,data):
  counts={}
  for row in data.values():
   for side in ("ce","pe"):
    signal=row.get(side,{}).get("signal","Insufficient data")
    counts[f"{side.upper()} {signal}"]=counts.get(f"{side.upper()} {signal}",0)+1
  return counts

 def populate_oi_table(self):
  self.oitree.delete(*self.oitree.get_children())
  for key,row in sorted(self.oi_current.items(),key=lambda item:item[1]["strike"]):
   ce=row.get("ce",{});pe=row.get("pe",{})
   self.oitree.insert("",END,iid=key,values=(
    row.get("strike"),
    self.display_delta(ce.get("premium_delta")),
    self.display_delta(ce.get("oi_delta"),0),
    ce.get("signal","Insufficient data"),
    self.display_delta(pe.get("premium_delta")),
    self.display_delta(pe.get("oi_delta"),0),
    pe.get("signal","Insufficient data")
   ))

 def display_delta(self,value,decimals=2):
  if value is None:
   return "—"
  return f"{value:+,.{decimals}f}"

 def update_oi_stats(self):
  if not getattr(self,"oi_stats",None): return
  counts=self.signal_counts(self.oi_current) if self.oi_current else {}
  shorts=counts.get("CE Short Build-up",0)+counts.get("PE Short Build-up",0)
  covering=counts.get("CE Short Covering",0)+counts.get("PE Short Covering",0)
  longs=counts.get("CE Fresh Long Build-up",0)+counts.get("PE Fresh Long Build-up",0)
  unwinding=counts.get("CE Long Unwinding",0)+counts.get("PE Long Unwinding",0)
  total_ce=sum((row.get("ce",{}).get("oi") or 0) for row in self.oi_current.values())
  total_pe=sum((row.get("pe",{}).get("oi") or 0) for row in self.oi_current.values())
  pcr=(total_pe/total_ce) if total_ce else 0
  self.oi_stats.configure(text=f"PCR {pcr:.2f}  •  OI unit: {'Lots' if self.oi_market_value()=='MCX' else 'Contracts'}  •  CE+PE signals: Short Build-up {shorts}  •  Short Covering {covering}  •  Fresh Long {longs}  •  Long Unwinding {unwinding}")

 def refresh_latest_oi(self):
  self.oi_current={}; self.oi_series_key=''; self.oi_compared_with=None; self.oi_latest_filename=''
  market=self.oi_market_value()
  if getattr(self,"snaps",None) is not None:
   latest_query={"data":{"$exists":True},"market":market}
   if market=="NSE":
    latest_query={"data":{"$exists":True},"$or":[{"market":"NSE"},{"market":{"$exists":False}}]}
   latest=self.snaps.find_one(latest_query,sort=[("imported_at",-1)])
  else: latest=None
  if latest:
   latest=self._recalculate_snapshot(latest)
   self.oi_current=latest.get("data",{}) or {}
   self.oi_latest_filename=latest.get("filename","")
   self.oi_series_key=latest.get("series_key","")
   self.oi_compared_with=latest.get("compared_with")
   self.oinfo.configure(text=f"{market} • Latest: {latest.get('filename','option-chain file')} • {len(self.oi_current)} strikes • {latest.get('imported_at','')}" )
  else:
   self.oinfo.configure(text=f"No {market} OI snapshots saved. Upload a {'Commodity Excel / CSV' if market=='MCX' else 'NSE CSV'} file to establish a baseline.")
  self.populate_oi_table(); self.update_oi_stats()
  if hasattr(self,"bs_strike_box"): self.refresh_bs_contracts()
  self.strike_result.configure(text="OI data refreshed. Select a strike or upload a new snapshot.")
  for label,metrics in ((self.ce_signal,self.ce_metrics),(self.pe_signal,self.pe_metrics)):
   label.configure(text="Waiting for comparison")
   metrics.configure(text="Premium Δ: —     OI Δ: —\nCurrent LTP: —     Current OI: —")

 def manage_oi_history(self):
  if getattr(self,"snaps",None) is None:
   return messagebox.showerror("MongoDB","Connect to MongoDB before managing OI history.")
  win=tb.Toplevel(self); win.title("OI Snapshot History"); win.geometry("760x440"); win.transient(self); win.grab_set()
  tb.Label(win,text="Saved OI snapshots",font=("Segoe UI",17,"bold")).pack(anchor=W,padx=14,pady=(14,4))
  tb.Label(win,text="Delete individual snapshots here. The trade journal is not affected.",bootstyle="secondary").pack(anchor=W,padx=14,pady=(0,10))
  tree=tb.Treeview(win,columns=("time","market","filename","matched","series"),show="headings",height=12)
  for col,title,width in [("time","IMPORTED AT",145),("market","MARKET",90),("filename","FILE NAME",220),("matched","MATCHED STRIKES",115),("series","SERIES KEY",180)]:
   tree.heading(col,text=title); tree.column(col,width=width,anchor=W)
  tree.pack(fill=BOTH,expand=True,padx=14)
  def reload_rows():
   tree.delete(*tree.get_children())
   for doc in self.snaps.find({}).sort("imported_at",-1):
    tree.insert("",END,iid=str(doc["_id"]),values=(str(doc.get("imported_at","")),doc.get("market","NSE"),doc.get("filename","option-chain"),doc.get("matched_strikes",0),doc.get("series_key","")))
  def delete_one():
   sel=tree.selection()
   if not sel: return messagebox.showinfo("Select snapshot","Select one snapshot to delete.",parent=win)
   if not messagebox.askyesno("Delete snapshot","Permanently delete the selected OI snapshot? This cannot be undone.",parent=win): return
   self.snaps.delete_one({"_id":ObjectId(sel[0])}); reload_rows(); self.refresh_latest_oi()
  buttons=tb.Frame(win,padding=14); buttons.pack(fill=X)
  tb.Button(buttons,text="Delete selected snapshot",bootstyle="danger",command=delete_one).pack(side=LEFT)
  tb.Button(buttons,text="Refresh",command=reload_rows).pack(side=LEFT,padx=8)
  tb.Button(buttons,text="Close",command=win.destroy).pack(side=RIGHT)
  reload_rows()

 def flush_oi_data(self):
  if getattr(self,"snaps",None) is None:
   return messagebox.showerror("MongoDB","Connect to MongoDB before clearing OI data.")
  count=self.snaps.count_documents({})
  if count==0:
   return messagebox.showinfo("OI Analyzer","There is no OI history to flush.")
  confirmed=messagebox.askyesno("Flush ALL OI Analyzer data",f"This permanently deletes all {count} saved OI snapshots and comparison history from MongoDB.\n\nYour trades, journal, and reports will NOT be deleted.\n\nContinue?",icon="warning")
  if not confirmed: return
  result=self.snaps.delete_many({})
  self.refresh_latest_oi()
  messagebox.showinfo("OI data cleared",f"Deleted {result.deleted_count} OI snapshots. Your trading journal remains untouched.")

 def export_oi_csv(self):
  if not self.oi_current:
   return messagebox.showinfo("OI Analyzer","No current OI snapshot is loaded for the selected market.")
  path=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")],initialfile="tradepulse_oi_analysis.csv")
  if not path: return
  keys=["strike","ce_ltp","ce_oi","ce_premium_delta","ce_oi_delta","ce_signal","pe_ltp","pe_oi","pe_premium_delta","pe_oi_delta","pe_signal"]
  with open(path,"w",newline="",encoding="utf-8-sig") as f:
   writer=csv.DictWriter(f,fieldnames=keys); writer.writeheader()
   for row in sorted(self.oi_current.values(),key=lambda x:x.get("strike",0)):
    ce=row.get("ce",{}); pe=row.get("pe",{})
    writer.writerow({"strike":row.get("strike"),"ce_ltp":ce.get("ltp"),"ce_oi":ce.get("oi"),"ce_premium_delta":ce.get("premium_delta"),"ce_oi_delta":ce.get("oi_delta"),"ce_signal":ce.get("signal"),"pe_ltp":pe.get("ltp"),"pe_oi":pe.get("oi"),"pe_premium_delta":pe.get("premium_delta"),"pe_oi_delta":pe.get("oi_delta"),"pe_signal":pe.get("signal")})
  messagebox.showinfo("OI Export",f"Current OI comparison exported to:\n{path}")

 def import_csv(self):
  p=filedialog.askopenfilename(filetypes=[("Option-chain files","*.csv *.xlsx"),("CSV files","*.csv"),("Excel workbooks","*.xlsx")])
  if not p:
   return
  try:
   market=self.oi_market_value()
   current=self.parse_option_csv(p,market=market)
   series_label=""
   if market=="MCX":
    series_label=self.oi_series_var.get().strip()
    if not series_label:
     series_label=os.path.splitext(os.path.basename(p))[0]
     self.oi_series_var.set(series_label)
    self.bs_settings.update_one({"_id":"mcx_series_label"},{"$set":{"value":series_label}},upsert=True)
   series_key=self.series_key_for_file(p,market=market,series_label=series_label)
   previous_doc=self.snaps.find_one(
    {"data":{"$exists":True},"series_key":series_key},
    sort=[("imported_at",-1)]
   )
   previous=previous_doc.get("data",{}) if previous_doc else {}
   same_snapshot=bool(previous_doc) and set(previous)==set(current) and all(
    previous[key].get(side,{}).get(field)==current[key].get(side,{}).get(field)
    for key in current for side in ("ce","pe") for field in ("ltp","oi")
   )
   if same_snapshot:
    messagebox.showinfo("Duplicate OI snapshot","This CSV contains the same option-chain values as the latest saved snapshot for this series. No duplicate snapshot was added. Upload a newer CSV.")
    return
   matched=0
   for key,row in current.items():
    old=previous.get(key)
    for side in ("ce","pe"):
     old_side=(old or {}).get(side,{})
     new_ltp=row[side].get("ltp")
     new_oi=row[side].get("oi")
     old_ltp=old_side.get("ltp")
     old_oi=old_side.get("oi")
     if old and old_ltp is not None and new_ltp is not None and old_oi is not None and new_oi is not None:
      dp=new_ltp-old_ltp
      doi=new_oi-old_oi
      row[side].update(premium_delta=dp,oi_delta=doi,signal=self.classify(dp,doi))
     elif old:
      row[side].update(premium_delta=None,oi_delta=None,signal="Insufficient data")
     else:
      row[side].update(premium_delta=None,oi_delta=None,signal="Baseline / new strike")
    if old:
     matched+=1
   compared=previous_doc is not None
   snap={
    "filename":os.path.basename(p),
    "market":market,
    "oi_unit":"lots" if market=="MCX" else "contracts",
    "series_label":series_label if market=="MCX" else "NSE",
    "series_key":series_key,
    "imported_at":datetime.now(),
    "data":current,
    "compared_with":previous_doc.get("filename") if previous_doc else None,
    "matched_strikes":matched
   }
   self.snaps.insert_one(snap)
   self.oi_current=current
   self.oi_latest_filename=os.path.basename(p)
   self.oi_series_key=series_key
   self.oi_compared_with=snap["compared_with"]
   if compared:
    counts=self.signal_counts(current)
    summary=f"{market} • {os.path.basename(p)} • {matched}/{len(current)} strikes matched • Previous: {previous_doc.get('filename')}"
    self.oinfo.configure(text=summary)
    messagebox.showinfo("OI snapshot comparison",f"Compared {matched} matching strikes with {previous_doc.get('filename')}.\n\nThe table now shows separate CE and PE positioning for every strike. Select a row or enter a strike price.")
   else:
    self.oinfo.configure(text=f"{market} • {series_label or 'NSE'} • {os.path.basename(p)} • {len(current)} strikes • BASELINE saved — upload the next file using the same contract / expiry key.")
    messagebox.showinfo("Baseline saved", f"This is the {market} baseline snapshot. Upload the next file for the same contract / expiry key later to calculate CE and PE positioning changes. {'Commodity OI is stored in lots; the file does not provide IV, so enter IV manually in the Black–Scholes calculator.' if market=='MCX' else 'NSE data format retained.'}")
   self.populate_oi_table()
   self.update_oi_stats()
   if hasattr(self,"bs_strike_box"): self.refresh_bs_contracts()
   # Re-evaluate the entered strike automatically after the next import.
   if self.strike_query.get().strip():
    self.analyze_strike()
   elif self.oitree.get_children():
    first=self.oitree.get_children()[0]
    self.oitree.selection_set(first)
    self.oitree.focus(first)
    self.on_oi_row_select()
  except Exception as e:
   messagebox.showerror("CSV import failed",str(e))

 def on_oi_row_select(self,_event=None):
  selected=self.oitree.selection()
  if not selected:
   return
  self.strike_query.set(selected[0])
  self.analyze_strike()

 def analyze_strike(self):
  strike=self.strike_query.get().replace(",","").strip()
  if not getattr(self,"oi_current",None):
   self.load_latest_oi()
  if not getattr(self,"oi_current",None):
   self.strike_result.configure(text="Upload an option-chain CSV first.")
   return
  try:
   key=strike_key(float(strike))
  except (TypeError,ValueError):
   self.strike_result.configure(text="Enter a valid numeric strike price.")
   return
  row=self.oi_current.get(key)
  if not row:
   self.strike_result.configure(text=f"Strike {strike} was not found in the latest snapshot.")
   return
  self.strike_result.configure(text=f"STRIKE {row['strike']} — latest snapshot comparison: CE and PE are analysed independently.")
  for side,label,metrics in (("ce",self.ce_signal,self.ce_metrics),("pe",self.pe_signal,self.pe_metrics)):
   item=row.get(side,{})
   signal=item.get("signal","Insufficient data")
   label.configure(text=signal)
   metrics.configure(text=(
    f"Premium change: {self.display_delta(item.get('premium_delta'))}   |   OI change: {self.display_delta(item.get('oi_delta'),0)}\n"
    f"Current premium (LTP): {self.display_delta(item.get('ltp'))}   |   Current OI ({'Lots' if self.oi_market_value()=='MCX' else 'Contracts'}): {self.display_delta(item.get('oi'),0)}"
   ))
 def calculator_ui(self):
  tb.Label(self.calculator,text="Black–Scholes Option Calculator",font=("Segoe UI",22,"bold")).pack(anchor=W)
  tb.Label(self.calculator,text="In-app European option pricing and Greeks. Strike and implied volatility are loaded from your latest saved option-chain snapshot.",bootstyle="secondary",wraplength=1100).pack(anchor=W,pady=(4,12))
  source=tb.Labelframe(self.calculator,text="DATABASE INPUTS",padding=12);source.pack(fill=X,pady=(0,10))
  self.bs_source_label=tb.Label(source,text="No option-chain snapshot loaded",bootstyle="secondary");self.bs_source_label.pack(anchor=W)
  row=tb.Frame(source);row.pack(fill=X,pady=8)
  tb.Label(row,text="Strike (from CSV)").pack(side=LEFT)
  self.bs_strike_var=tk.StringVar()
  self.bs_strike_box=tb.Combobox(row,textvariable=self.bs_strike_var,width=16,state="readonly")
  self.bs_strike_box.pack(side=LEFT,padx=(6,14));self.bs_strike_box.bind("<<ComboboxSelected>>",lambda _e:self.load_bs_database_values())
  tb.Label(row,text="IV source").pack(side=LEFT)
  self.bs_side_var=tk.StringVar(value="CE")
  self.bs_side_box=tb.Combobox(row,textvariable=self.bs_side_var,values=["CE","PE"],width=7,state="readonly")
  self.bs_side_box.pack(side=LEFT,padx=6);self.bs_side_box.bind("<<ComboboxSelected>>",lambda _e:self.load_bs_database_values())
  self.bs_market_label=tb.Label(source,text="Selected CSV LTP: —  |  Database IV: —",bootstyle="info");self.bs_market_label.pack(anchor=W)

  assumptions=tb.Labelframe(self.calculator,text="PRICING ASSUMPTIONS",padding=12);assumptions.pack(fill=X,pady=(0,10))
  self.bs_vars={k:tk.StringVar(value=v) for k,v in [("spot",""),("expiry",""),("time","15:30"),("volatility",""),("rate","6.5"),("dividend","0.0"),("ex_div_date","")]}
  grid=tb.Frame(assumptions);grid.pack(fill=X)
  fields=[("spot","Spot / underlying price"),("expiry","Expiry date YYYY-MM-DD"),("time","Expiry time HH:MM"),("volatility","Volatility / IV (%)"),("rate","Risk-free rate (%)"),("dividend","Cash dividend ₹ / share"),("ex_div_date","Ex-dividend date YYYY-MM-DD")]
  for i,(key,label) in enumerate(fields):
   r=i//3;c=i%3
   box=tb.Frame(grid,padding=5);box.grid(row=r,column=c,sticky="ew",padx=4,pady=3);grid.columnconfigure(c,weight=1)
   tb.Label(box,text=label).pack(anchor=W)
   tb.Entry(box,textvariable=self.bs_vars[key]).pack(fill=X,pady=(3,0))
  tb.Label(assumptions,text="Spot is not in the sample CSV; enter it manually. LTP is from the saved CSV snapshot, not live streaming data. Expiry is read from the file name when possible. Dividend is ₹ per share; set the ex-dividend date if it occurs before expiry. Risk-free rate is an editable assumption (initial value 6.5%).",wraplength=1100,bootstyle="secondary").pack(anchor=W,pady=(7,0))
  buttons=tb.Frame(self.calculator);buttons.pack(fill=X,pady=3)
  tb.Button(buttons,text="Calculate option value & Greeks",bootstyle="success",command=self.calculate_black_scholes).pack(side=LEFT,padx=4)
  tb.Button(buttons,text="Reload inputs from latest CSV",command=self.refresh_bs_contracts).pack(side=LEFT,padx=4)
  self.bs_error=tb.Label(self.calculator,text="",bootstyle="danger",wraplength=1100);self.bs_error.pack(anchor=W,pady=4)

  result=tb.Labelframe(self.calculator,text="BLACK–SCHOLES RESULTS",padding=12);result.pack(fill=BOTH,expand=True,pady=8)
  self.bs_result_source=tb.Label(result,text="Enter spot, verify expiry and calculate.",bootstyle="secondary");self.bs_result_source.pack(anchor=W,pady=(0,8))
  cards=tb.Frame(result);cards.pack(fill=X)
  metrics=[("call_premium","Call option premium"),("put_premium","Put option premium"),("call_delta","Call delta"),("put_delta","Put delta"),("gamma","Option gamma"),("call_theta","Call theta / day"),("put_theta","Put theta / day"),("call_rho","Call rho / 1% rate"),("put_rho","Put rho / 1% rate"),("vega","Vega / 1% IV")]
  for i,(key,label) in enumerate(metrics):
   card=tb.Frame(cards,padding=10,bootstyle="secondary");card.grid(row=i//5,column=i%5,sticky="nsew",padx=4,pady=4)
   cards.columnconfigure(i%5,weight=1)
   tb.Label(card,text=label,font=("Segoe UI",8)).pack(anchor=W)
   val=tb.Label(card,text="—",font=("Segoe UI",13,"bold"),bootstyle="info");val.pack(anchor=W,pady=(5,0));self.bs_result_labels[key]=val
  self.bs_comparison_label=tb.Label(result,text="CSV premium vs theoretical premium: —",bootstyle="secondary",wraplength=1100);self.bs_comparison_label.pack(anchor=W,pady=10)
  tb.Label(result,text="Theta is shown per calendar day. Vega and Rho are shown per 1 percentage-point change. Both call and put values use the selected CE / PE IV from the database. Cash dividend is ₹ per share and is PV-adjusted to the ex-dividend date (approximation).",wraplength=1100,bootstyle="secondary").pack(anchor=W)
  self.refresh_bs_contracts()

 def _bs_expiry_from_filename(self,filename):
  match=re.search(r"(\d{1,2})[-_ ]([A-Za-z]{3})[-_ ](\d{4})",filename or "")
  if not match:return ""
  try:return datetime.strptime("{}-{}-{}".format(*match.groups()),"%d-%b-%Y").strftime("%Y-%m-%d")
  except ValueError:return ""

 def refresh_bs_contracts(self):
  if not hasattr(self,"bs_strike_box"):return
  strikes=sorted(float(row.get("strike",float(key))) for key,row in self.oi_current.items())
  values=[f"{v:g}" for v in strikes]
  self.bs_strike_box["values"]=values
  if values and self.bs_strike_var.get() not in values:self.bs_strike_var.set(values[0])
  if self.oi_latest_filename:
   self.bs_source_label.configure(text=f"Latest saved database snapshot: {self.oi_latest_filename}")
   expiry=self._bs_expiry_from_filename(self.oi_latest_filename)
   if expiry:self.bs_vars["expiry"].set(expiry)
  else:self.bs_source_label.configure(text="No option-chain snapshot loaded. Upload a CSV in the OI Analyzer tab.")
  self.load_bs_database_values()

 def load_bs_database_values(self):
  if not hasattr(self,"bs_market_label"):return
  try:key=strike_key(float(self.bs_strike_var.get()))
  except (ValueError,TypeError):
   self.bs_market_label.configure(text="Selected CSV LTP: —  |  Database IV: —");return
  row=self.oi_current.get(key)
  if not row:
   self.bs_vars["volatility"].set("")
   self.bs_market_label.configure(text="Selected contract is not available in the latest snapshot.");return
  side=self.bs_side_var.get().lower();item=row.get(side,{})
  iv=item.get("iv");ltp=item.get("ltp")
  self.bs_vars["volatility"].set(f"{iv:.2f}" if iv is not None and iv>0 else "")
  self.bs_market_label.configure(text=f"{side.upper()} CSV LTP: {rs(ltp) if ltp is not None else '—'}  |  Implied volatility: {f'{iv:.2f}%' if iv is not None else 'Not available in saved snapshot'}")
  self.bs_error.configure(text="")

 def calculate_black_scholes(self):
  try:
   s=float(self.bs_vars["spot"].get().replace(",",""));k=float(self.bs_strike_var.get().replace(",",""))
   vol=float(self.bs_vars["volatility"].get())/100.0;r=float(self.bs_vars["rate"].get())/100.0;dividend=float(self.bs_vars["dividend"].get() or "0")
   expiry=datetime.strptime(self.bs_vars["expiry"].get().strip()+" "+self.bs_vars["time"].get().strip(),"%Y-%m-%d %H:%M")
   now=datetime.now();seconds=(expiry-now).total_seconds();t=seconds/(365.0*24*3600)
   if s<=0 or k<=0 or vol<=0:raise ValueError("Spot, strike and volatility must be greater than zero.")
   if dividend<0:raise ValueError("Cash dividend cannot be negative.")
   if t<=0:raise ValueError("Expiry timestamp is in the past. Select a future expiry date and time.")
   q=0.0;pv_dividend=0.0
   if dividend>0:
    ex_date_text=self.bs_vars["ex_div_date"].get().strip()
    if not ex_date_text:raise ValueError("Enter the ex-dividend date when a cash dividend is expected before expiry.")
    ex_date=datetime.strptime(ex_date_text+" 15:30","%Y-%m-%d %H:%M")
    if ex_date<=now or ex_date>expiry:raise ValueError("Ex-dividend date must be after now and on or before option expiry.")
    t_dividend=(ex_date-now).total_seconds()/(365.0*24*3600)
    pv_dividend=dividend*math.exp(-r*t_dividend)
    adjusted_spot=s-pv_dividend
    if adjusted_spot<=0:raise ValueError("Present value of dividend must be less than spot price.")
    q=-math.log(adjusted_spot/s)/t
   sqrt_t=math.sqrt(t);d1=(math.log(s/k)+(r-q+0.5*vol*vol)*t)/(vol*sqrt_t);d2=d1-vol*sqrt_t
   cdf=lambda x:0.5*(1+math.erf(x/math.sqrt(2)))
   pdf=math.exp(-0.5*d1*d1)/math.sqrt(2*math.pi);dr=math.exp(-r*t);dq=math.exp(-q*t)
   call=s*dq*cdf(d1)-k*dr*cdf(d2);put=k*dr*cdf(-d2)-s*dq*cdf(-d1)
   call_delta=dq*cdf(d1);put_delta=dq*(cdf(d1)-1);gamma=dq*pdf/(s*vol*sqrt_t)
   common=-(s*dq*pdf*vol)/(2*sqrt_t)
   call_theta=(common-r*k*dr*cdf(d2)+q*s*dq*cdf(d1))/365.0
   put_theta=(common+r*k*dr*cdf(-d2)-q*s*dq*cdf(-d1))/365.0
   vega=s*dq*pdf*sqrt_t/100.0;call_rho=k*t*dr*cdf(d2)/100.0;put_rho=-k*t*dr*cdf(-d2)/100.0
   values={"call_premium":call,"put_premium":put,"call_delta":call_delta,"put_delta":put_delta,"gamma":gamma,"call_theta":call_theta,"put_theta":put_theta,"call_rho":call_rho,"put_rho":put_rho,"vega":vega}
   for key,value in values.items():self.bs_result_labels[key].configure(text=f"{value:,.6f}" if key in ("gamma","call_delta","put_delta") else f"{value:,.4f}")
   try:
    row=self.oi_current.get(strike_key(k),{});side=self.bs_side_var.get().lower();market=row.get(side,{}).get("ltp")
   except Exception:market=None
   theoretical=call if side=="ce" else put
   self.bs_result_source.configure(text=f"Underlying {s:,.2f}  •  Strike {k:,.2f}  •  IV {vol*100:.2f}%  •  T {t*365:.2f} days  •  Selected IV {side.upper()}  •  PV dividend ₹{pv_dividend:,.2f}")
   self.bs_comparison_label.configure(text=f"Selected {side.upper()} CSV LTP: {rs(market) if market is not None else '—'}  |  Theoretical {side.upper()} premium: {rs(theoretical)}  |  Model − CSV LTP: {rs(theoretical-market) if market is not None else '—'}")
   self.bs_error.configure(text="")
   if getattr(self,"bs_settings",None) is not None:
    self.bs_settings.update_one({"_id":"black_scholes"},{"$set":{"spot":s,"risk_free_rate_pct":r*100,"dividend_amount":dividend,"ex_dividend_date":self.bs_vars["ex_div_date"].get().strip(),"effective_dividend_yield_pct":q*100,"updated_at":datetime.now()}},upsert=True)
  except Exception as e:
   self.bs_error.configure(text=f"Cannot calculate: {e}")

 def tip_ui(self):
  tb.Label(self.tips,text="WhatsApp trade tip",font=("Segoe UI",22,"bold")).pack(anchor=W)
  self.tip={}
  for k,label in [("symbol","Instrument"),("action","BUY / SELL"),("entry","Entry"),("sl","Stop-loss"),("t1","Target 1"),("t2","Target 2"),("expiry","Expiry"),("reason","Analysis / OI reasoning")]:
   r=tb.Frame(self.tips);r.pack(fill=X,pady=5);tb.Label(r,text=label,width=23).pack(side=LEFT);v=tk.StringVar();self.tip[k]=v;tb.Entry(r,textvariable=v).pack(side=LEFT,fill=X,expand=True)
  tb.Button(self.tips,text="Open WhatsApp message",bootstyle="success",command=self.whatsapp).pack(anchor=W,pady=16)
  tb.Label(self.tips,text="WhatsApp opens a prefilled message. Review and send it yourself.",bootstyle="secondary").pack(anchor=W)
 def docs(self):return list(self.col.find().sort("trade_date",-1)) if self.col is not None else []
 def refresh(self):
  if self.col is None:return
  docs=self.docs();q=self.q.get().lower() if hasattr(self,"q") else "";fd=self.fd.get() if hasattr(self,"fd") else "";td=self.td.get() if hasattr(self,"td") else ""
  filtered=[d for d in docs if q in (d.get("symbol","")+" "+d.get("notes","")).lower() and (not fd or d.get("trade_date","")>=fd) and (not td or d.get("trade_date","")<=td)]
  for t in [getattr(self,"tree",None),getattr(self,"recent",None)]:
   if t:t.delete(*t.get_children())
  pnl=sum(n(d.get("pnl",0)) for d in docs);wins=sum(n(d.get("pnl",0))>0 for d in docs)
  for k,v in [("pnl",rs(pnl)),("count",str(len(docs))),("win",f"{wins/len(docs)*100:.1f}%" if docs else "0%"),("open",str(sum(d.get("status")=="Open" for d in docs)))]:self.kpis[k].configure(text=v)
  for d in filtered:
   vals=(d.get("trade_date",""),d.get("symbol",""),d.get("side",""),d.get("qty",0),d.get("entry",0),d.get("exit",0),d.get("sl",0),d.get("target",0),rs(n(d.get("pnl",0))),d.get("status",""))
   self.tree.insert("",END,iid=str(d["_id"]),values=vals);self.recent.insert("",END,values=(vals[0],vals[1],vals[2],vals[4],vals[5],vals[8]))
 def form(self,doc=None):
  if self.col is None:return messagebox.showerror("MongoDB","Connect to MongoDB first.")
  w=tb.Toplevel(self);w.title("Trade record");w.geometry("480x650");w.grab_set();fields=[("trade_date","Date",date.today().isoformat()),("symbol","Symbol",""),("side","Side BUY/SELL","BUY"),("qty","Quantity","1"),("entry","Entry","0"),("exit","Exit","0"),("sl","Stop-loss","0"),("target","Target","0"),("charges","Charges","0"),("status","Status Open/Closed","Open"),("notes","Notes","")]
  vs={}
  for k,label,default in fields:
   r=tb.Frame(w,padding=5);r.pack(fill=X);tb.Label(r,text=label,width=20).pack(side=LEFT);v=tk.StringVar(value=str(doc.get(k,default)) if doc else default);vs[k]=v;tb.Entry(r,textvariable=v).pack(side=LEFT,fill=X,expand=True)
  def save():
   try:
    d={k:v.get().strip() for k,v in vs.items()}
    if not d["symbol"]:raise ValueError("Symbol required")
    for k in ["qty","entry","exit","sl","target","charges"]:d[k]=n(d[k])
    d["pnl"]=(d["exit"]-d["entry"])*d["qty"]*(1 if d["side"].upper()=="BUY" else -1)-d["charges"]
    d["updated_at"]=datetime.now()
    if doc:self.col.update_one({"_id":doc["_id"]},{"$set":d})
    else:d["created_at"]=datetime.now();self.col.insert_one(d)
    w.destroy();self.refresh()
   except Exception as e:messagebox.showerror("Invalid record",str(e),parent=w)
  tb.Button(w,text="Save trade",bootstyle="success",command=save).pack(pady=15)
 def selected(self):
  s=self.tree.selection()
  return self.col.find_one({"_id":ObjectId(s[0])}) if s else None
 def edit(self):
  d=self.selected()
  if d:self.form(d)
  else:messagebox.showinfo("Select","Select a trade first.")
 def delete(self):
  d=self.selected()
  if d and messagebox.askyesno("Confirm","Delete selected trade?"):self.col.delete_one({"_id":d["_id"]});self.refresh()
 def csv(self):
  p=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")])
  if not p:return
  keys=["trade_date","symbol","side","qty","entry","exit","sl","target","charges","pnl","status","notes"]
  with open(p,"w",newline="",encoding="utf-8-sig") as f:
   wr=csv.DictWriter(f,fieldnames=keys);wr.writeheader()
   for d in self.docs():wr.writerow({k:d.get(k,"") for k in keys})
  messagebox.showinfo("Export","CSV report saved.")
 def pdf(self):
  p=filedialog.asksaveasfilename(defaultextension=".pdf",filetypes=[("PDF","*.pdf")])
  if not p:return
  ds=self.docs();c=canvas.Canvas(p,pagesize=landscape(A4));w,h=landscape(A4);c.setFont("Helvetica-Bold",18);c.drawString(35,h-40,"TradePulse Trading Report");y=h-75
  c.setFont("Helvetica",8);heads=["Date","Symbol","Side","Qty","Entry","Exit","P&L","Status"];xs=[35,130,260,320,370,430,500,590]
  for x,t in zip(xs,heads):c.drawString(x,y,t)
  y-=18
  for d in ds:
   vals=[d.get("trade_date",""),d.get("symbol",""),d.get("side",""),d.get("qty",""),d.get("entry",""),d.get("exit",""),round(n(d.get("pnl",0)),2),d.get("status","")]
   for x,t in zip(xs,vals):c.drawString(x,y,str(t)[:22])
   y-=14
   if y<35:c.showPage();y=h-40
  c.save();messagebox.showinfo("Export","PDF report saved.")
 def whatsapp(self):
  v={k:x.get().strip() for k,x in self.tip.items()}
  msg=f"📊 TRADEPULSE TRADE SETUP\nInstrument: {v['symbol']}\nAction: {v['action']}\nEntry: {v['entry']}\nStop-loss: {v['sl']}\nTarget 1: {v['t1']}\nTarget 2: {v['t2']}\nExpiry: {v['expiry']}\nAnalysis: {v['reason']}\n\nManage risk. Trading involves risk."
  webbrowser.open("https://wa.me/?text="+urllib.parse.quote(msg))
if __name__=="__main__":App().mainloop()
