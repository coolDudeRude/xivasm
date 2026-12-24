include(init.s)

_main:
  FOR(h, 0, h < 10, `store h, [h+1]', `
    FOR(w, 0, w < 10, `store w, [w+1]', `
      store %_out_h, [h]
      store %_out_w, [w]
      sprintf %_out_hw, "${_out_h} * 10 + ${_out_w} = %s", [h * 10 + w]
      asis "echo ${_out_hw}"
    ')
  ')
  ret [0]
