import cv2,numpy as np,onnxruntime as o
s=o.InferenceSession('isnet.onnx'); n=s.get_inputs()[0].name
for k in 'ab':
    im=cv2.imread(k+'.jpg')
    x=cv2.resize(im,(1024,1024))[:,:,::-1].astype('f4')/255-.5
    p=s.run(None,{n:x.transpose(2,0,1)[None]})[0][0,0]; p=(p-p.min())/(p.max()-p.min())
    p=cv2.resize(p,(756,1344)); cv2.imwrite(k+'_fg.png',(p*255).astype('u1'))
    cv2.imwrite(k+'_v.jpg',np.hstack([im,cv2.cvtColor((p*255).astype('u1'),cv2.COLOR_GRAY2BGR)]))
