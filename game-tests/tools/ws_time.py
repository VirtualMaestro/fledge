import socket,sys,time,os
P=int(sys.argv[1])
def go(name,parts,want):
    s=socket.create_connection(('127.0.0.1',P)); s.settimeout(60)
    s.sendall(b'GET / HTTP/1.1\r\nHost: a\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n')
    b=b''
    while b'\r\n\r\n' not in b: b+=s.recv(1000)
    t=time.time(); n=0
    import threading
    def w():
        try:
            for p in parts: s.sendall(p)
        except OSError as e: print('send',e)
    th=threading.Thread(target=w); th.start()
    try:
        while n<want:
            x=s.recv(1<<20)
            if not x: break
            n+=len(x)
    except TimeoutError: n='timeout'
    print(name,round(time.time()-t,3),n if n!=0 else 'closed',flush=True); s.close()
fr=lambda op,fin,d: bytes([(0x80 if fin else 0)|op,0x80|len(d),0,0,0,0])+d
for n in (50000,200000,800000,3200000): go(f'fragments of 1 byte {n}',[fr(1,0,b'a')+fr(0,0,b'a')*n+fr(0,1,b'a')],3)
for n in (50000,200000,800000,3200000): go(f'empty fragments {n}',[fr(1,0,b'a')+fr(0,0,b'')*n+fr(0,1,b'a')],3)
for n in (20000,80000,320000): go(f'small messages {n}',[fr(1,1,b'a')*n],3*n)
for n in (20000,80000,320000): go(f'pings {n}',[fr(9,1,b'')*n],2*n)
for n in (20000,80000): go(f'fragments with pings {n}',[fr(1,0,b'a'*100)+(fr(9,1,b'')+fr(0,0,b'a'*100))*n+fr(0,1,b'a')],2*n)
