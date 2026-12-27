import resource,subprocess,sys
try: p=subprocess.run(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=60)
except subprocess.TimeoutExpired: print('slow'); sys.exit()
print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if p.returncode==0 else 'fail', p.stdout.decode().split()[-1] if p.stdout else '')
