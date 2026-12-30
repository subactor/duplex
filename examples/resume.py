"""Start before or after the chat example. Ctrl+C to stop. No messages submitted."""
import argparse
import asyncio

from duplex.follower import follow


async def display(row):
    print(row['conversation_id'],row['seq'],row['event_hash'][:12],row['type'],row.get('document',{}).get('classification',''),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--conversation',default='c-01')
    p.add_argument('--consumer',default='viewer-1')
    p.add_argument("--grpc-port",type=int)
    args=p.parse_args()
    asyncio.run(follow(args.consumer,args.conversation,display,grpc_port=args.grpc_port))
