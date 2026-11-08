// 1 次の RC 応答 dy/dt = 1 - y を陽的オイラー法で解き、各時刻の y を 1 行ずつ出す（basics.csv の rc_numeric 列と同じ計算）。
// 実行: cd src/Go/rc_euler && mise exec -- go run .
package main

import (
	"fmt"
	"math"
	"strconv"
)

func main() {
	const dt, stop = 0.02, 5.0
	y := 0.0
	for i := 0; i <= int(math.Round(stop/dt)); i++ {
		fmt.Println(strconv.FormatFloat(y, 'g', -1, 64))
		y += dt * (1 - y)
	}
}
