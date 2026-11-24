import sys, os, unittest
sys.path.insert(0, '/data/Dexmart/rag'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mvp4, patch
variant = sys.argv[1]
if variant != 'orig':
    a, b, c = {'A+Bb+C': (True, 'byte', True), 'A+C': (True, False, True), 'A2+C': ('caption', False, True)}[variant]
    mvp4.check = patch.make(a, b, c)
suite = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[2:])
r = unittest.TextTestRunner(verbosity=0).run(suite)
print(variant, 'run', r.testsRun, 'fail', len(r.failures), 'err', len(r.errors))
for t, tb in r.failures + r.errors: print('FAILED', t.id(), tb.strip().splitlines()[-1][:200])
