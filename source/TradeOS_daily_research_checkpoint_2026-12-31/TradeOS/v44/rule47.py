def exit_rule(price,sigma,policy):
 # Observe daily opens through k-1 only. Execute on k.
 for k in range(2,len(price)):
  past=price[:k];low=past.min();x=past[-1]
  if policy in ['target','combined'] and x<=1-2*sigma:return k,'target'
  if policy in ['trail','combined'] and low<=1-sigma and x>=low+sigma:return k,'trail'
  if policy in ['reversal','combined'] and k>=3 and x>past[-2]>past[-3]:return k,'reversal'
  if k>=7:
   if policy not in ['extend','combined']:return k,'time'
   if not (x<1 and x<past[-3]):return k,'fade'
   if k==14:return k,'maximum'
 return len(price)-1,'data end'
