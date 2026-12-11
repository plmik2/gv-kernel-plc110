import sys
src = open('builder_6.6.89_mtk.sh', encoding='utf-8').read()
inject = '''
# ===== 注入 gv.c =====
echo ">>> 注入 gv.c（自定义）"
if [ -f /tmp/gv_inject.sh ]; then
  bash /tmp/gv_inject.sh "$PWD/common"
else
  echo "!! 找不到 /tmp/gv_inject.sh"
fi
# ===== 注入结束 =====

'''
anchor = '# ===== 添加 defconfig 配置项 ====='
if 'gv_inject' in src:
    print('已注入过，跳过')
elif anchor in src:
    src = src.replace(anchor, inject + anchor, 1)
    open('builder_6.6.89_mtk.sh', 'w', encoding='utf-8').write(src)
    print('注入点已插入')
else:
    print('!! 未找到锚点')
    sys.exit(1)
